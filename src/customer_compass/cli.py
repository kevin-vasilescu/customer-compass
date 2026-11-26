"""Command-line interface."""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path
from typing import Annotated

import pandas as pd
import typer

from customer_compass import __version__
from customer_compass.analysis import AnalysisResult, analyze
from customer_compass.config import Config
from customer_compass.io import DataError, load_orders
from customer_compass.lists import write_lists
from customer_compass.report import _money, _pct
from customer_compass.sample_data import generate_orders
from customer_compass.segments import SEGMENT_ORDER

app = typer.Typer(
    add_completion=False,
    no_args_is_help=True,
    help="Turn an orders export into RFM segments, lifetime value, churn signals and campaign lists.",
)


def _version(value: bool) -> None:
    if value:
        typer.echo(f"compass {__version__}")
        raise typer.Exit()


@app.callback()
def main(
    version: Annotated[bool, typer.Option("--version", callback=_version, is_eager=True,
                                          help="Show the version and exit.")] = False,
) -> None:
    """Customer Compass."""


def _fail(problems: list[str]) -> typer.Exit:
    for p in problems:
        typer.echo(f"error: {p}", err=True)
    return typer.Exit(1)


def _date(value: str | None) -> date | None:
    if value is None:
        return None
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        raise typer.BadParameter("use YYYY-MM-DD") from None


def _run(path: Path, as_of: str | None, margin: float, lookback: int | None = None) -> AnalysisResult:
    try:
        extra = {} if lookback is None else {"migration_lookback_days": lookback}
        config = Config(as_of=_date(as_of), default_margin=margin, **extra)  # type: ignore[arg-type]
    except ValueError as exc:
        raise typer.BadParameter(str(exc)) from None
    try:
        return analyze(load_orders(path), config)
    except DataError as exc:
        raise _fail(exc.problems) from None
    except ValueError as exc:
        raise _fail([str(exc)]) from None


def _summary(res: AnalysisResult, top: int) -> str:
    k = res.kpis()
    r = res.retention_info
    p = res.pareto()
    lines = [
        f"As of {res.as_of.date()}",
        f"Customers: {k['customers']:,}   Orders: {k['orders']:,}",
        f"Revenue: {_money(k['revenue'])}   Gross profit: {_money(k['gross_profit'])}",
        f"Repeat rate: {_pct(k['repeat_rate'])}   Retention: {_pct(r.retention)}   "
        f"Predicted CLV: {_money(r.predicted_clv)}",
        f"Top {_pct(res.config.pareto_top_share)} of customers earn {_pct(p['top_share'])} of revenue",
        "",
        f"{'Segment':<18}{'Customers':>10}{'Share':>8}{'Revenue':>14}{'Rev share':>11}",
    ]
    for s, row in res.segments().iterrows():
        lines.append(f"{s:<18}{row.customers:>10,}{_pct(row.customer_share):>8}"
                     f"{_money(row.revenue):>14}{_pct(row.revenue_share):>11}")
    risk = res.lapse_risk().head(top).reset_index()
    lines += ["", f"Top {top} lapse-risk customers by gross profit:"]
    if risk.empty:
        lines.append("  none")
    for x in risk.itertuples():
        lines.append(f"  {x.customer_id}  gross profit {_money(x.gross_profit)}  "
                     f"{x.recency_days} days since last order (usually every {x.avg_gap_days:.0f})")
    for w in res.warnings:
        lines.append(f"warning: {w}")
    return "\n".join(lines)


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def _choice(value: str, allowed: list[str]) -> str:
    if value not in allowed:
        raise typer.BadParameter(f"choose one of: {', '.join(allowed)}")
    return value


def _csv(df: pd.DataFrame) -> str:
    return df.to_csv(lineterminator="\n")


@app.command()
def analyze_cmd(
    orders_csv: Annotated[Path, typer.Argument(help="Orders CSV file.")],
    as_of: Annotated[str | None, typer.Option(help="Reference date YYYY-MM-DD.")] = None,
    default_margin: Annotated[float, typer.Option(help="Margin for rows without cost.")] = 0.40,
    fmt: Annotated[str, typer.Option("--format", help="md, json or csv.")] = "md",
    out: Annotated[Path | None, typer.Option(help="Write the full report here.")] = None,
    top: Annotated[int, typer.Option(min=1, help="Rows in top tables.")] = 10,
) -> None:
    """Analyze an orders file and print a summary."""
    _choice(fmt, ["md", "json", "csv", "xlsx", "html"])
    if fmt in ("xlsx", "html"):
        typer.echo(f"error: format '{fmt}' is not available in this release", err=True)
        raise typer.Exit(2)
    res = _run(orders_csv, as_of, default_margin)
    typer.echo(_summary(res, top))
    if out is not None:
        body = {"md": lambda: res.to_markdown(top), "json": res.to_json,
                "csv": lambda: _csv(res.customers)}[fmt]()
        _write(out, body)
        typer.echo(f"Report written to {out}")


app.command("analyze")(analyze_cmd)


@app.command()
def lists(
    orders_csv: Annotated[Path, typer.Argument(help="Orders CSV file.")],
    out: Annotated[Path, typer.Option(help="Output folder.")],
    segment: Annotated[str | None, typer.Option(help="Only this segment.")] = None,
    as_of: Annotated[str | None, typer.Option(help="Reference date YYYY-MM-DD.")] = None,
) -> None:
    """Write one campaign CSV per segment plus lapse_risk.csv."""
    if segment is not None:
        _choice(segment, SEGMENT_ORDER)
    res = _run(orders_csv, as_of, 0.40)
    files = write_lists(res.lists(), out, segment)
    typer.echo(f"Wrote {len(files)} files to {out}")


@app.command()
def migrate(
    orders_csv: Annotated[Path, typer.Argument(help="Orders CSV file.")],
    lookback_days: Annotated[int, typer.Option(min=1, help="Days to look back.")] = 90,
    fmt: Annotated[str, typer.Option("--format", help="md, json or csv.")] = "md",
    out: Annotated[Path | None, typer.Option(help="Write the result here.")] = None,
    as_of: Annotated[str | None, typer.Option(help="Reference date YYYY-MM-DD.")] = None,
) -> None:
    """Show how customers moved between segments."""
    _choice(fmt, ["md", "json", "csv"])
    res = _run(orders_csv, as_of, 0.40, lookback_days)
    mig = res.migration()
    matrix, flows = mig["matrix"], mig["flows"]
    if fmt == "csv":
        text = _csv(matrix)
    elif fmt == "json":
        import json

        text = json.dumps({"previous_date": mig["previous_date"],
                           "matrix": {str(p): {str(c): int(v) for c, v in r.items()}
                                      for p, r in matrix.iterrows()},
                           "top_flows": flows.to_dict("records")}, indent=2) + "\n"
    else:
        rows = "\n".join(f"| {x.previous} | {x.current} | {x.customers} |" for x in flows.itertuples())
        text = (f"# Segment migration\n\nFrom {mig['previous_date']} to {res.as_of.date()}\n\n"
                f"| From | To | Customers |\n|---|---|---|\n{rows}\n")
    if out is None:
        typer.echo(text, nl=False)
    else:
        _write(out, text)
        typer.echo(f"Migration written to {out}")


@app.command()
def validate(orders_csv: Annotated[Path, typer.Argument(help="Orders CSV file.")]) -> None:
    """Check an orders file and list problems with row numbers."""
    res = _run(orders_csv, None, 0.40)
    typer.echo(f"OK: {res.rows_read} rows, {len(res.customers)} customers")
    for w in res.warnings:
        typer.echo(f"warning: {w}")


@app.command()
def sample(
    out: Annotated[Path, typer.Option(help="Output folder.")],
    customers: Annotated[int, typer.Option(min=1, help="Number of customers.")] = 2000,
    months: Annotated[int, typer.Option(min=1, help="Months of history.")] = 30,
    seed: Annotated[int, typer.Option(help="Random seed.")] = 42,
) -> None:
    """Write a deterministic synthetic orders.csv."""
    df = generate_orders(customers, months, seed)
    out.mkdir(parents=True, exist_ok=True)
    df.to_csv(out / "orders.csv", index=False, lineterminator="\n")
    typer.echo(f"Wrote {len(df):,} orders for {customers:,} customers to {out / 'orders.csv'}")
