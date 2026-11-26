"""Per-customer aggregates, scoring and segmentation."""

from __future__ import annotations

import numpy as np
import pandas as pd

from customer_compass.cadence import cadence
from customer_compass.config import Config
from customer_compass.rfm import mid_rank_scores
from customer_compass.segments import assign_segment


def gross_profit(revenue: pd.Series, cost: pd.Series, default_margin: float) -> pd.Series:
    """Row-level gross profit.

    Args:
        revenue: Order revenue.
        cost: Order cost, NaN where unknown.
        default_margin: Margin applied to rows without cost.

    Returns:
        ``revenue - cost`` where cost is present, else ``revenue * default_margin``.
    """
    return (revenue - cost).where(cost.notna(), revenue * default_margin)


def order_gaps(orders: pd.DataFrame) -> pd.Series:
    """Day gaps between consecutive orders of each customer (same-day gives 0).

    Args:
        orders: Orders with ``customer_id``, ``order_date`` and ``order_id``.

    Returns:
        One gap per order except each customer's first, indexed like ``orders``.
    """
    ordered = orders.sort_values(["customer_id", "order_date", "order_id"])
    gaps = ordered.groupby("customer_id", sort=False)["order_date"].diff().dt.days
    return gaps.dropna()


def build_customers(orders: pd.DataFrame, as_of: pd.Timestamp, config: Config) -> pd.DataFrame:
    """Aggregate, score and segment customers using orders on or before ``as_of``.

    Args:
        orders: Clean orders; must include a ``gross_profit`` column.
        as_of: Reference date.
        config: Analysis settings.

    Returns:
        One row per customer, indexed by customer_id and sorted by it.
    """
    o = orders[orders["order_date"] <= as_of].sort_values(["customer_id", "order_date", "order_id"])
    if o.empty:
        return pd.DataFrame()
    o = o.assign(gap=o.groupby("customer_id", sort=False)["order_date"].diff().dt.days)
    g = o.groupby("customer_id", sort=True)
    c = pd.DataFrame(
        {
            "customer_name": g["customer_name"].first(),
            "customer_email": g["customer_email"].first(),
            "orders": g["order_id"].count(),
            "revenue": g["revenue"].sum(),
            "gross_profit": g["gross_profit"].sum(),
            "first_order_date": g["order_date"].min(),
            "last_order_date": g["order_date"].max(),
            "avg_gap_days": g["gap"].mean(),
        }
    )
    c["recency_days"] = (as_of - c["last_order_date"]).dt.days.astype("int64")
    c["aov"] = c["revenue"] / c["orders"]
    cad = [
        cadence(
            None if np.isnan(gap) else float(gap),
            last.date(),
            int(rec),
            int(n),
            config.lapse_min_orders,
            config.lapse_overdue_ratio,
        )
        for gap, last, rec, n in zip(
            c["avg_gap_days"], c["last_order_date"], c["recency_days"], c["orders"], strict=True
        )
    ]
    c["expected_next_order"] = [x.expected_next_order for x in cad]
    c["overdue_ratio"] = [x.overdue_ratio for x in cad]
    c["lapse_risk"] = [x.lapse_risk for x in cad]
    c["r_score"] = mid_rank_scores(c["recency_days"], config.bins, higher_is_better=False)
    c["f_score"] = mid_rank_scores(c["orders"], config.bins)
    c["m_score"] = mid_rank_scores(c["revenue"], config.bins)
    c["rfm_code"] = (
        c["r_score"].astype(str) + c["f_score"].astype(str) + c["m_score"].astype(str)
    )
    c["segment"] = [
        assign_segment(int(r), int(f), int(m), int(n))
        for r, f, m, n in zip(c["r_score"], c["f_score"], c["m_score"], c["orders"], strict=True)
    ]
    return c
