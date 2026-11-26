"""Purchase cadence and lapse risk."""

from __future__ import annotations

from datetime import date, timedelta
from typing import NamedTuple


class Cadence(NamedTuple):
    """Cadence figures for one customer."""

    expected_next_order: date | None
    overdue_ratio: float | None
    lapse_risk: bool


def cadence(
    avg_gap_days: float | None,
    last_order: date,
    recency_days: int,
    n_orders: int,
    min_orders: int = 3,
    overdue_threshold: float = 2.0,
) -> Cadence:
    """Compute the expected next order, overdue ratio and lapse flag.

    Args:
        avg_gap_days: Mean days between consecutive orders, ``None`` if one order.
        last_order: Date of the most recent order.
        recency_days: Days from the last order to the as-of date.
        n_orders: Number of orders.
        min_orders: Minimum orders before lapse risk can be flagged.
        overdue_threshold: Overdue ratio that triggers the flag.

    Returns:
        A ``Cadence``. The expected date rounds the gap half to even (Python ``round``).
        The ratio is ``None`` when the gap is missing or zero.
    """
    if avg_gap_days is None:
        return Cadence(None, None, False)
    expected = last_order + timedelta(days=round(avg_gap_days))
    if avg_gap_days == 0:
        return Cadence(expected, None, False)
    ratio = recency_days / avg_gap_days
    return Cadence(expected, ratio, n_orders >= min_orders and ratio >= overdue_threshold)
