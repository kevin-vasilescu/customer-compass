"""Orchestration: turn clean orders into an ``AnalysisResult``."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import timedelta
from typing import Any

import pandas as pd

from customer_compass.clv import expected_lifetime, predicted_clv, retention
from customer_compass.concentration import pareto_share
from customer_compass.config import Config
from customer_compass.customers import build_customers, gross_profit, order_gaps
from customer_compass.migration import migration_matrix, top_flows
from customer_compass.segments import SEGMENT_ACTIONS, SEGMENT_ORDER

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


@dataclass(frozen=True)
class RetentionResult:
    """Retention and CLV figures. Every field is ``None`` when not computable."""

    retention: float | None = None
    annual_churn: float | None = None
    expected_lifetime_years: float | None = None
    annual_gp_per_active: float | None = None
    predicted_clv: float | None = None
    active_a: int | None = None
    active_b: int | None = None
    retained: int | None = None


def _retention_block(
    orders: pd.DataFrame, as_of: pd.Timestamp, config: Config, warnings: list[str]
) -> RetentionResult:
    w = config.retention_window_days
    mid = as_of - timedelta(days=w)
    low = as_of - timedelta(days=2 * w)
    if orders["order_date"].min() > as_of - timedelta(days=2 * w - 1):
        warnings.append(
            f"History is shorter than two retention windows ({2 * w} days); "
            "retention and CLV are not available."
        )
        return RetentionResult()
    dates = orders["order_date"]
    a = orders[(dates > low) & (dates <= mid)]
    b = orders[(dates > mid) & (dates <= as_of)]
    set_a = set(a["customer_id"])
    set_b = set(b["customer_id"])
    rate = retention(set_a, set_b)
    if rate is None:
        warnings.append("No customers were active in the earlier retention window; CLV is not available.")
        return RetentionResult(active_a=0, active_b=len(set_b))
    lifetime = expected_lifetime(rate, config.max_lifetime_years)
    gp_active = float(b["gross_profit"].sum() / len(set_b)) if set_b else None
    return RetentionResult(
        retention=rate,
        annual_churn=1 - rate,
        expected_lifetime_years=lifetime,
        annual_gp_per_active=gp_active,
        predicted_clv=predicted_clv(gp_active, lifetime),
        active_a=len(set_a),
        active_b=len(set_b),
        retained=len(set_a & set_b),
    )


@dataclass
class AnalysisResult:
    """Everything computed for one orders file.

    Attributes:
        config: Settings used.
        as_of: Reference date used.
        orders: Clean orders used in the analysis (with ``gross_profit``).
        customers: One row per customer with metrics, scores and segment.
        warnings: Non-fatal data warnings.
        retention_info: Retention and CLV figures.
        rows_read: Rows in the input.
        rows_dropped_nonpositive: Rows dropped for revenue <= 0.
        rows_after_as_of: Rows ignored for being later than ``as_of``.
    """

    config: Config
    as_of: pd.Timestamp
    orders: pd.DataFrame
    customers: pd.DataFrame
    warnings: list[str]
    retention_info: RetentionResult
    rows_read: int
    rows_dropped_nonpositive: int
    rows_after_as_of: int
    _cache: dict[Any, Any] = field(default_factory=dict, repr=False)

    def segments(self) -> pd.DataFrame:
        """Segment summary table with shares, averages and suggested actions."""
        c = self.customers
        total_rev = c["revenue"].sum()
        g = c.groupby("segment")
        t = pd.DataFrame(
            {
                "customers": g.size(),
                "revenue": g["revenue"].sum(),
                "avg_recency_days": g["recency_days"].mean(),
                "avg_frequency": g["orders"].mean(),
                "avg_aov": g["aov"].mean(),
                "avg_gross_profit": g["gross_profit"].mean(),
            }
        )
        t.insert(1, "customer_share", t["customers"] / len(c))
        t.insert(3, "revenue_share", t["revenue"] / total_rev)
        t = t.reindex([s for s in SEGMENT_ORDER if s in t.index])
        t["suggested_action"] = [SEGMENT_ACTIONS[s] for s in t.index]
        t.index.name = "segment"
        return t

    def kpis(self) -> dict[str, float | int | None]:
        """Portfolio KPIs."""
        c = self.customers
        revenue = float(c["revenue"].sum())
        gp = float(c["gross_profit"].sum())
        n_orders = int(c["orders"].sum())
        gaps = order_gaps(self.orders[self.orders["order_date"] <= self.as_of])
        return {
            "customers": len(c),
            "orders": n_orders,
            "revenue": revenue,
            "gross_profit": gp,
            "gross_margin": gp / revenue if revenue else None,
            "aov": revenue / n_orders if n_orders else None,
            "repeat_rate": float((c["orders"] >= 2).sum() / len(c)),
            "median_days_between_orders": float(gaps.median()) if len(gaps) else None,
        }

    def pareto(self) -> dict[str, Any]:
        """Revenue concentration: ``k``, ``top_share`` and the cumulative ``curve``."""
        k, share, curve = pareto_share(self.customers["revenue"], self.config.pareto_top_share)
        return {"top_customers": k, "top_share": share, "curve": curve}

    def migration(self, lookback_days: int | None = None) -> dict[str, Any]:
        """Segment transitions between ``as_of - lookback_days`` and ``as_of``.

        Args:
            lookback_days: Defaults to ``config.migration_lookback_days``.

        Returns:
            A dict with ``previous_date``, ``matrix`` and ``flows`` (top 10).
        """
        days = lookback_days or self.config.migration_lookback_days
        prev_date = self.as_of - timedelta(days=days)
        prev = build_customers(self.orders, prev_date, self.config)
        prev_seg = prev["segment"] if not prev.empty else pd.Series(dtype="object")
        matrix = migration_matrix(prev_seg, self.customers["segment"])
        return {
            "previous_date": prev_date.date().isoformat(),
            "matrix": matrix,
            "flows": top_flows(matrix, 10),
        }

    def rfm_grid(self) -> pd.DataFrame:
        """Customer counts with recency score as rows and frequency score as columns."""
        levels = range(1, self.config.bins + 1)
        grid = pd.crosstab(self.customers["r_score"], self.customers["f_score"])
        return grid.reindex(index=levels, columns=levels, fill_value=0)

    def lapse_risk(self) -> pd.DataFrame:
        """Customers flagged as lapse risks, highest gross profit first."""
        c = self.customers[self.customers["lapse_risk"]]
        return c.sort_values(["gross_profit"], ascending=False, kind="stable")

    def lists(self) -> dict[str, pd.DataFrame]:
        """Campaign lists keyed by segment name, plus ``lapse_risk``."""
        from customer_compass.lists import build_lists

        return build_lists(self.customers)

    def to_json(self) -> str:
        """Serialise the report as JSON (never includes emails)."""
        from customer_compass.report import to_json

        return to_json(self)

    def to_markdown(self, top: int = 10) -> str:
        """Render the report as Markdown (never includes emails)."""
        from customer_compass.report import to_markdown

        return to_markdown(self, top)


def analyze(orders: pd.DataFrame, config: Config = Config()) -> AnalysisResult:
    """Run the full analysis on clean orders.

    Args:
        orders: Output of ``load_orders`` (or a DataFrame with the same columns).
        config: Analysis settings.

    Returns:
        An ``AnalysisResult``.

    Raises:
        ValueError: If no usable orders remain.
    """
    rows_read = len(orders)
    warnings: list[str] = []
    as_of = pd.Timestamp(config.as_of) if config.as_of else orders["order_date"].max()
    o = orders.copy()
    after = int((o["order_date"] > as_of).sum())
    if after:
        warnings.append(f"{after} rows dated after {as_of.date()} were ignored.")
    o = o[o["order_date"] <= as_of]
    bad = int((o["revenue"] <= 0).sum())
    if bad:
        warnings.append(f"{bad} rows with revenue <= 0 were dropped (net refunds upstream).")
    o = o[o["revenue"] > 0]
    if o.empty:
        raise ValueError("no orders with positive revenue on or before the as-of date")
    no_cost = int(o["cost"].isna().sum())
    if no_cost:
        warnings.append(
            f"{no_cost} rows have no cost; default margin {config.default_margin:.0%} was applied."
        )
    o = o.assign(gross_profit=gross_profit(o["revenue"], o["cost"], config.default_margin))
    names = o.dropna(subset=["customer_name"]).groupby("customer_id")["customer_name"].nunique()
    if int((names > 1).sum()):
        warnings.append(
            f"{int((names > 1).sum())} customers have several names; the earliest-order name is used."
        )
    emails = o["customer_email"].dropna().drop_duplicates()
    malformed = int((~emails.str.match(EMAIL_RE)).sum())
    if malformed:
        warnings.append(f"{malformed} malformed email addresses were kept as is.")
    customers = build_customers(o, as_of, config)
    if len(customers) < 30:
        warnings.append(f"Only {len(customers)} customers; segments are unreliable below 30.")
    info = _retention_block(o, as_of, config, warnings)
    return AnalysisResult(
        config=config,
        as_of=as_of,
        orders=o,
        customers=customers,
        warnings=warnings,
        retention_info=info,
        rows_read=rows_read,
        rows_dropped_nonpositive=bad,
        rows_after_as_of=after,
    )
