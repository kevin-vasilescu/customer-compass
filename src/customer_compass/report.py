"""Markdown and JSON reports. Customer emails are never included."""

from __future__ import annotations

import json
import math
from typing import TYPE_CHECKING, Any

import numpy as np
import pandas as pd

from customer_compass.segments import SEGMENT_ACTIONS

if TYPE_CHECKING:
    from customer_compass.analysis import AnalysisResult

SCHEMA_VERSION = 1


def _clean(obj: Any) -> Any:
    if isinstance(obj, dict):
        return {str(k): _clean(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_clean(v) for v in obj]
    if isinstance(obj, (pd.Timestamp,)):
        return obj.date().isoformat()
    if hasattr(obj, "isoformat"):
        return obj.isoformat()
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (float, np.floating)):
        f = float(obj)
        return round(f, 4) if math.isfinite(f) else None
    if obj is None or isinstance(obj, (str, bool, int)):
        return obj
    return None if pd.isna(obj) else str(obj)


def _risk_rows(result: AnalysisResult, top: int) -> list[dict[str, Any]]:
    risk = result.lapse_risk().head(top).reset_index()
    cols = ["customer_id", "customer_name", "orders", "revenue", "gross_profit",
            "recency_days", "avg_gap_days", "overdue_ratio", "expected_next_order"]
    cols = [c for c in cols if c in risk.columns]
    return [{k: v for k, v in r.items() if not (k == "customer_name" and pd.isna(v))}
            for r in risk[cols].to_dict("records")]


def to_json(result: AnalysisResult, top: int = 10) -> str:
    """Build the JSON report (schema documented in docs/usage.md)."""
    seg = result.segments().reset_index()
    mig = result.migration()
    info = result.retention_info
    doc = {
        "schema_version": SCHEMA_VERSION,
        "as_of": result.as_of,
        "rows": {
            "read": result.rows_read,
            "dropped_nonpositive_revenue": result.rows_dropped_nonpositive,
            "ignored_after_as_of": result.rows_after_as_of,
        },
        "warnings": result.warnings,
        "kpis": result.kpis(),
        "segments": seg.to_dict("records"),
        "rfm_grid": {str(r): {str(f): int(v) for f, v in row.items()}
                     for r, row in result.rfm_grid().iterrows()},
        "pareto": result.pareto(),
        "retention": info.__dict__,
        "top_lapse_risk": _risk_rows(result, top),
        "migration": {
            "previous_date": mig["previous_date"],
            "matrix": {str(p): {str(c): int(v) for c, v in row.items()}
                       for p, row in mig["matrix"].iterrows()},
            "top_flows": mig["flows"].to_dict("records"),
        },
    }
    return json.dumps(_clean(doc), indent=2, ensure_ascii=False) + "\n"


def _money(x: float | None) -> str:
    return "n/a" if x is None else f"{x:,.2f}"


def _pct(x: float | None) -> str:
    return "n/a" if x is None else f"{x * 100:.1f}%"


def _table(headers: list[str], rows: list[list[str]]) -> str:
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    lines += ["| " + " | ".join(r) + " |" for r in rows]
    return "\n".join(lines)


def to_markdown(result: AnalysisResult, top: int = 10) -> str:
    """Build the Markdown report."""
    k = result.kpis()
    out = ["# Customer Compass report", "",
           f"- As of: {result.as_of.date()}",
           f"- Rows read: {result.rows_read}; dropped (revenue <= 0): {result.rows_dropped_nonpositive}; "
           f"ignored (after as-of): {result.rows_after_as_of}"]
    if result.warnings:
        out += ["", "## Warnings", ""] + [f"- {w}" for w in result.warnings]
    out += ["", "## Key figures", "", _table(["Metric", "Value"], [
        ["Customers", f"{k['customers']:,}"], ["Orders", f"{k['orders']:,}"],
        ["Revenue", _money(k["revenue"])], ["Gross profit", _money(k["gross_profit"])],
        ["Gross margin", _pct(k["gross_margin"])], ["Average order value", _money(k["aov"])],
        ["Repeat rate", _pct(k["repeat_rate"])],
        ["Median days between orders", "n/a" if k["median_days_between_orders"] is None
         else f"{k['median_days_between_orders']:.1f}"]])]
    seg = result.segments()
    out += ["", "## Segments", "", _table(
        ["Segment", "Customers", "Share", "Revenue", "Revenue share", "Avg recency (days)",
         "Avg orders", "Avg AOV", "Avg gross profit", "Suggested action"],
        [[s, f"{r.customers:,}", _pct(r.customer_share), _money(r.revenue), _pct(r.revenue_share),
          f"{r.avg_recency_days:.1f}", f"{r.avg_frequency:.2f}", _money(r.avg_aov),
          _money(r.avg_gross_profit), SEGMENT_ACTIONS[s]] for s, r in seg.iterrows()])]
    grid = result.rfm_grid()
    out += ["", "## RFM grid (customers; rows = recency score, columns = frequency score)", "",
            _table(["R \\ F"] + [str(c) for c in grid.columns],
                   [[str(r)] + [f"{v:,}" for v in row] for r, row in grid.iterrows()])]
    p = result.pareto()
    out += ["", "## Revenue concentration", "",
            f"The top {p['top_customers']:,} customers ({_pct(result.config.pareto_top_share)} of the base) "
            f"generate {_pct(p['top_share'])} of revenue."]
    r = result.retention_info
    out += ["", "## Retention and lifetime value", ""]
    if r.retention is None:
        out.append("Not available for this data (see warnings).")
    else:
        out.append(_table(["Metric", "Value"], [
            ["Retention", _pct(r.retention)], ["Annual churn", _pct(r.annual_churn)],
            ["Expected lifetime (years)", f"{r.expected_lifetime_years:.2f}"],
            ["Annual gross profit per active customer", _money(r.annual_gp_per_active)],
            ["Predicted CLV", _money(r.predicted_clv)]]))
    risk = result.lapse_risk().head(top).reset_index()
    out += ["", f"## Top {top} lapse-risk customers by gross profit", ""]
    if risk.empty:
        out.append("No customers are flagged.")
    else:
        out.append(_table(["Customer", "Name", "Orders", "Gross profit", "Days since last order",
                           "Avg gap (days)", "Overdue ratio"],
                          [[str(x.customer_id), "" if pd.isna(x.customer_name) else str(x.customer_name),
                            str(x.orders), _money(x.gross_profit), str(x.recency_days),
                            f"{x.avg_gap_days:.1f}", f"{x.overdue_ratio:.2f}"] for x in risk.itertuples()]))
    mig = result.migration()
    out += ["", f"## Segment migration since {mig['previous_date']}", ""]
    out.append(_table(["From", "To", "Customers"],
                      [[str(x.previous), str(x.current), str(x.customers)] for x in mig["flows"].itertuples()]))
    return "\n".join(out) + "\n"
