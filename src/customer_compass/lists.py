"""Campaign lists."""

from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

from customer_compass.segments import SEGMENT_ACTIONS, SEGMENT_ORDER

BASE_COLUMNS = [
    "customer_id",
    "customer_name",
    "customer_email",
    "rfm_code",
    "recency_days",
    "orders",
    "revenue",
    "gross_profit",
    "last_order_date",
    "suggested_action",
]


def safe_filename(name: str) -> str:
    """Make a segment name safe for Windows, macOS and Linux file names.

    Args:
        name: Any text.

    Returns:
        Lower-case text with runs of non-word characters replaced by ``_``.
    """
    cleaned = re.sub(r"[^\w]+", "_", name, flags=re.UNICODE).strip("_").lower()
    return cleaned or "list"


def _frame(customers: pd.DataFrame) -> pd.DataFrame:
    df = customers.copy()
    df["suggested_action"] = df["segment"].map(SEGMENT_ACTIONS)
    df["last_order_date"] = df["last_order_date"].dt.strftime("%Y-%m-%d")
    df = df.reset_index()
    cols = [
        c
        for c in BASE_COLUMNS
        if c in df.columns and (c not in ("customer_name", "customer_email") or df[c].notna().any())
    ]
    return df[cols]


def build_lists(customers: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Build one list per segment and a ``lapse_risk`` list.

    Args:
        customers: The ``AnalysisResult.customers`` table.

    Returns:
        Mapping of list name to DataFrame. Contact columns are included only when
        the data has them. Lists are sorted by revenue, largest first.
    """
    out: dict[str, pd.DataFrame] = {}
    for seg in SEGMENT_ORDER:
        part = customers[customers["segment"] == seg].sort_values("revenue", ascending=False, kind="stable")
        if not part.empty:
            out[seg] = _frame(part)
    risk = customers[customers["lapse_risk"]].sort_values("gross_profit", ascending=False, kind="stable")
    risky = _frame(risk)
    extra = risk[["overdue_ratio"]].reset_index(drop=True)
    extra["expected_next_order"] = risk["expected_next_order"].astype(str).to_numpy()
    out["lapse_risk"] = pd.concat([risky, extra], axis=1)
    return out


def write_lists(lists: dict[str, pd.DataFrame], directory: str | Path, only: str | None = None) -> list[Path]:
    """Write lists as CSV files plus ``lists_index.csv``.

    Args:
        lists: Output of ``build_lists``.
        directory: Target folder, created if needed.
        only: Optional segment name; only that segment (and lapse_risk) is written.

    Returns:
        Paths of the files written.
    """
    out_dir = Path(directory)
    out_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    index_rows = []
    for name, df in lists.items():
        if only is not None and name not in (only, "lapse_risk"):
            continue
        path = out_dir / ("lapse_risk.csv" if name == "lapse_risk" else f"{safe_filename(name)}.csv")
        df.to_csv(path, index=False)
        written.append(path)
        index_rows.append({"list": name, "file": path.name, "customers": len(df)})
    index = out_dir / "lists_index.csv"
    pd.DataFrame(index_rows, columns=["list", "file", "customers"]).to_csv(index, index=False)
    written.append(index)
    return written
