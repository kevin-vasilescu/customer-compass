"""Retention and customer lifetime value."""

from __future__ import annotations


def retention(active_a: set[str], active_b: set[str]) -> float | None:
    """Share of customers active in window A who are also active in window B.

    Args:
        active_a: Customers with an order in the earlier window.
        active_b: Customers with an order in the later window.

    Returns:
        ``|A & B| / |A|`` or ``None`` when ``A`` is empty.
    """
    if not active_a:
        return None
    return len(active_a & active_b) / len(active_a)


def expected_lifetime(retention_rate: float, max_years: float = 10) -> float:
    """Expected lifetime in years, ``min(1 / churn, max_years)``.

    Args:
        retention_rate: Annual retention in [0, 1].
        max_years: Cap applied to the lifetime; also used when churn is zero.

    Returns:
        Lifetime in years.
    """
    churn = 1 - retention_rate
    if churn <= 0:
        return float(max_years)
    return min(1 / churn, float(max_years))


def predicted_clv(annual_gp_per_active: float | None, lifetime_years: float) -> float | None:
    """Predicted CLV: annual gross profit per active customer times lifetime.

    Args:
        annual_gp_per_active: Gross profit in window B divided by active customers.
        lifetime_years: Expected lifetime in years.

    Returns:
        The estimate, or ``None`` if the annual figure is unavailable.
    """
    if annual_gp_per_active is None:
        return None
    return annual_gp_per_active * lifetime_years
