"""Revenue concentration (Pareto)."""

from __future__ import annotations

import math

import pandas as pd


def pareto_share(revenue: pd.Series, top_share: float = 0.20) -> tuple[int, float | None, list[float]]:
    """Share of revenue earned by the top customers.

    Args:
        revenue: Revenue per customer, indexed by customer_id.
        top_share: Fraction of customers counted as the top group.

    Returns:
        ``(k, share, curve)`` where ``k = ceil(top_share * customers)``, ``share`` is
        the revenue fraction of the first ``k`` customers (``None`` if total revenue
        is zero) and ``curve`` is the cumulative revenue fraction, largest first.
    """
    n = len(revenue)
    total = float(revenue.sum())
    if n == 0 or total == 0:
        return 0, None, []
    ordered = revenue.sort_index().sort_values(ascending=False, kind="stable")
    k = math.ceil(top_share * n - 1e-9)
    curve = (ordered.cumsum() / total).astype(float).tolist()
    return k, float(ordered.iloc[:k].sum() / total), curve
