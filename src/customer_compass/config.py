"""Analysis configuration."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class Config:
    """Settings that control an analysis run.

    Attributes:
        as_of: Reference date. ``None`` means the latest order date in the data.
        default_margin: Gross margin applied to rows without cost, in (0, 1].
        bins: Number of RFM score levels.
        retention_window_days: Length of one retention window in days.
        max_lifetime_years: Cap for the expected customer lifetime.
        lapse_overdue_ratio: Overdue ratio at or above which lapse risk is flagged.
        lapse_min_orders: Minimum orders before lapse risk can be flagged.
        migration_lookback_days: Default look-back for segment migration.
        pareto_top_share: Share of customers counted as the "top" group.
    """

    as_of: date | None = None
    default_margin: float = 0.40
    bins: int = 5
    retention_window_days: int = 365
    max_lifetime_years: float = 10
    lapse_overdue_ratio: float = 2.0
    lapse_min_orders: int = 3
    migration_lookback_days: int = 90
    pareto_top_share: float = 0.20

    def __post_init__(self) -> None:
        if not 0 < self.default_margin <= 1:
            raise ValueError("default_margin must be in (0, 1]")
        if self.bins < 2:
            raise ValueError("bins must be at least 2")
        if self.retention_window_days < 1:
            raise ValueError("retention_window_days must be at least 1")
        if self.max_lifetime_years <= 0:
            raise ValueError("max_lifetime_years must be positive")
        if self.migration_lookback_days < 1:
            raise ValueError("migration_lookback_days must be at least 1")
        if not 0 < self.pareto_top_share <= 1:
            raise ValueError("pareto_top_share must be in (0, 1]")
