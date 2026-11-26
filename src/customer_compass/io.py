"""Loading and validating the orders CSV."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

REQUIRED = ["order_id", "customer_id", "order_date", "revenue"]
OPTIONAL = ["cost", "customer_name", "customer_email", "channel"]
MAX_SHOWN = 50


class DataError(Exception):
    """Raised when the input file is unusable.

    Attributes:
        problems: Human-readable problems, each with a row number when relevant.
    """

    def __init__(self, problems: list[str]) -> None:
        super().__init__("; ".join(problems))
        self.problems = problems


def _numeric(col: pd.Series) -> pd.Series:
    out = pd.to_numeric(col.str.strip(), errors="coerce")
    return out.where(np.isfinite(out))


def load_orders(path: str | Path) -> pd.DataFrame:
    """Read and validate an orders CSV.

    Args:
        path: Location of the CSV file.

    Returns:
        A DataFrame with columns order_id, customer_id, order_date (datetime64),
        revenue, cost, customer_name, customer_email and channel.

    Raises:
        DataError: If the file is missing, empty or contains invalid rows.
    """
    p = Path(path)
    if not p.is_file():
        raise DataError([f"file not found: {p}"])
    try:
        raw = pd.read_csv(p, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    except pd.errors.EmptyDataError:
        raise DataError(["file is empty"]) from None
    except (pd.errors.ParserError, UnicodeDecodeError) as exc:
        raise DataError([f"cannot parse CSV: {exc}"]) from None
    raw.columns = [str(c).strip() for c in raw.columns]
    missing = [c for c in REQUIRED if c not in raw.columns]
    if missing:
        raise DataError([f"missing required columns: {', '.join(missing)}"])
    if raw.empty:
        raise DataError(["file has a header but no data rows"])

    for col in OPTIONAL:
        if col not in raw.columns:
            raw[col] = ""
    row = pd.Series(raw.index + 2, index=raw.index)
    problems: list[str] = []

    def flag(mask: pd.Series, text: str) -> None:
        for r in row[mask]:
            problems.append(f"row {r}: {text}")

    oid = raw["order_id"].str.strip()
    cid = raw["customer_id"].str.strip()
    flag(oid == "", "empty order_id")
    flag(cid == "", "empty customer_id")
    dup = oid.ne("") & oid.duplicated(keep="first")
    for i in raw.index[dup]:
        problems.append(f"row {row[i]}: duplicate order_id '{oid[i]}'")

    dates = pd.to_datetime(
        raw["order_date"].str.strip().str[:10], format="%Y-%m-%d", errors="coerce"
    )
    flag(dates.isna(), "unparsable order_date (expected YYYY-MM-DD)")
    revenue = _numeric(raw["revenue"])
    flag(revenue.isna(), "revenue is not a number")
    cost_text = raw["cost"].str.strip()
    cost = _numeric(cost_text)
    flag(cost_text.ne("") & cost.isna(), "cost is not a number")
    flag(cost < 0, "cost is negative")

    if problems:
        extra = len(problems) - MAX_SHOWN
        shown = problems[:MAX_SHOWN]
        if extra > 0:
            shown.append(f"... and {extra} more problems")
        raise DataError(shown)

    def text(name: str) -> pd.Series:
        s = raw[name].str.strip()
        return s.where(s != "", np.nan)

    return pd.DataFrame(
        {
            "order_id": oid,
            "customer_id": cid,
            "order_date": dates,
            "revenue": revenue,
            "cost": cost,
            "customer_name": text("customer_name"),
            "customer_email": text("customer_email"),
            "channel": text("channel"),
        }
    ).reset_index(drop=True)
