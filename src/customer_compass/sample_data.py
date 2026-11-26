"""Deterministic synthetic orders for demos and tests."""

from __future__ import annotations

from datetime import date, timedelta

import numpy as np
import pandas as pd

END_DATE = date(2025, 12, 31)
CHANNELS = ["web", "store", "marketplace"]
MARGINS = [0.25, 0.40, 0.55]


def _walk(rng: np.random.Generator, start: int, end: int, gap: float) -> list[int]:
    days = []
    t = start
    while t <= end:
        days.append(t)
        t += max(1, int(rng.normal(gap, gap * 0.25)))
    return days


def generate_orders(customers: int = 2000, months: int = 30, seed: int = 42) -> pd.DataFrame:
    """Generate a synthetic orders table.

    Archetypes: champions, loyal regulars, new customers, one-and-done buyers,
    seasonal holiday buyers, lapsed high-value customers, discount hunters and
    wholesale accounts. Names and emails are obviously fake (``@example.com``).

    Args:
        customers: Number of customers.
        months: Length of history in 30-day months, ending 2025-12-31.
        seed: Random seed; the same arguments always give the same table.

    Returns:
        Orders in the input format, sorted by date then order_id.
    """
    rng = np.random.default_rng(seed)
    horizon = months * 30
    shares = [
        ("champion", 0.05),
        ("loyal", 0.15),
        ("new", 0.12),
        ("one_and_done", 0.25),
        ("seasonal", 0.10),
        ("lapsed", 0.06),
        ("discount", 0.15),
    ]
    kinds: list[str] = []
    for kind, share in shares:
        kinds += [kind] * int(customers * share)
    wholesale = max(3, customers // 100)
    kinds += ["wholesale"] * wholesale
    kinds += ["loyal"] * max(0, customers - len(kinds))
    kinds = kinds[:customers]
    rows = []
    for i, kind in enumerate(kinds, start=1):
        days: list[int]
        aov = 60.0
        margin: float | None = None
        if kind == "champion":
            days = _walk(rng, int(rng.integers(0, horizon // 3)), horizon, 28)
            aov = float(rng.uniform(90, 160))
        elif kind == "loyal":
            days = _walk(rng, int(rng.integers(0, horizon // 2)), horizon, 60)
            aov = float(rng.uniform(55, 100))
        elif kind == "new":
            days = [int(rng.integers(max(0, horizon - 45), horizon + 1))]
            aov = float(rng.uniform(40, 90))
        elif kind == "one_and_done":
            days = [int(rng.integers(0, horizon + 1))]
            aov = float(rng.uniform(30, 90))
        elif kind == "seasonal":
            days = []
            for year_end in range(horizon, 0, -365):
                if rng.random() < 0.8:
                    for _ in range(int(rng.integers(1, 3))):
                        days.append(year_end - int(rng.integers(0, 40)))
            days = sorted({d for d in days if d >= 0}) or [horizon - 10]
            aov = float(rng.uniform(70, 140))
        elif kind == "lapsed":
            days = _walk(rng, 0, int(horizon * 0.4), 30)
            aov = float(rng.uniform(150, 300))
        elif kind == "discount":
            days = _walk(rng, int(rng.integers(0, horizon // 2)), horizon, 18)
            aov = float(rng.uniform(15, 30))
            margin = 0.15
        else:
            days = _walk(rng, int(rng.integers(0, 60)), horizon, 30)
            aov = float(rng.uniform(800, 2500))
            margin = 0.20
        start = END_DATE - timedelta(days=horizon)
        for d in days:
            revenue = round(float(aov * rng.lognormal(0, 0.25)), 2)
            m = margin if margin is not None else float(rng.choice(MARGINS))
            has_cost = rng.random() < 0.9
            rows.append(
                {
                    "customer_id": f"C{i:05d}",
                    "order_date": (start + timedelta(days=d)).isoformat(),
                    "revenue": revenue,
                    "cost": round(revenue * (1 - m), 2) if has_cost else "",
                    "customer_name": f"Sample Customer {i:05d}",
                    "customer_email": f"customer{i:05d}@example.com",
                    "channel": str(rng.choice(CHANNELS, p=[0.6, 0.25, 0.15])),
                }
            )
    df = pd.DataFrame(rows).sort_values(["order_date", "customer_id"], kind="stable")
    df.insert(0, "order_id", [f"ORD-{n:07d}" for n in range(1, len(df) + 1)])
    return df.reset_index(drop=True)
