from __future__ import annotations

from datetime import date

import pandas as pd


def make_orders(rows: list[tuple[str, str, str, float, float | None]], **extra: str) -> pd.DataFrame:
    """Rows are (order_id, customer_id, YYYY-MM-DD, revenue, cost)."""
    df = pd.DataFrame(rows, columns=["order_id", "customer_id", "order_date", "revenue", "cost"])
    df["order_date"] = pd.to_datetime(df["order_date"])
    df["cost"] = df["cost"].astype(float)
    df["customer_name"] = extra.get("name")
    df["customer_email"] = extra.get("email")
    df["channel"] = None
    return df


AS_OF = date(2025, 4, 1)


def typed_sample(customers: int, months: int, seed: int) -> pd.DataFrame:
    from customer_compass.sample_data import generate_orders

    df = generate_orders(customers, months, seed)
    df["order_date"] = pd.to_datetime(df["order_date"])
    df["cost"] = pd.to_numeric(df["cost"], errors="coerce")
    return df
