"""Segment rules and suggested actions."""

from __future__ import annotations

SEGMENT_ORDER = [
    "Champions",
    "Loyal",
    "Potential Loyalist",
    "New Customers",
    "Promising",
    "Can't Lose Them",
    "At Risk",
    "About to Sleep",
    "Hibernating",
    "Lost",
]

SEGMENT_ACTIONS = {
    "Champions": "Reward, ask for reviews and referrals, early access",
    "Loyal": "Upsell and loyalty tier-up",
    "Potential Loyalist": "Offer membership, recommend related products",
    "New Customers": "Welcome series, second-purchase incentive",
    "Promising": "Limited-time offer to build frequency",
    "Can't Lose Them": "Personal outreach with a high-value win-back offer",
    "At Risk": "Win-back campaign, personalized reminder, short survey",
    "About to Sleep": "Reactivation nudge with popular products",
    "Hibernating": "Low-cost reactivation, then suppress from paid campaigns",
    "Lost": "Suppress from paid campaigns, occasional re-engagement test",
}


def assign_segment(r: int, f: int, m: int, n_orders: int) -> str:
    """Assign one segment using the first matching rule.

    Args:
        r: Recency score (1-5, 5 is most recent).
        f: Frequency score (1-5).
        m: Monetary score (1-5).
        n_orders: Raw number of orders, used to detect new customers.

    Returns:
        The segment name. The rules cover every input.
    """
    fm = (f + m) / 2
    if r >= 4 and fm >= 4:
        return "Champions"
    if r >= 3 and fm >= 4:
        return "Loyal"
    if r <= 2 and fm >= 4:
        return "Can't Lose Them"
    if r >= 4 and n_orders == 1:
        return "New Customers"
    if r >= 3 and fm >= 3:
        return "Potential Loyalist"
    if r >= 3:
        return "Promising"
    if r <= 2 and fm >= 3:
        return "At Risk"
    if r == 2:
        return "About to Sleep"
    if fm >= 2:
        return "Hibernating"
    return "Lost"
