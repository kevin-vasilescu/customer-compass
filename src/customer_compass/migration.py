"""Segment migration between two dates."""

from __future__ import annotations

import pandas as pd

NEW = "(new)"


def migration_matrix(previous: pd.Series, current: pd.Series) -> pd.DataFrame:
    """Count customers per (previous segment, current segment) pair.

    Args:
        previous: Segment per customer at the earlier date.
        current: Segment per customer at the later date.

    Returns:
        A matrix with previous segments as rows and current segments as columns.
        Customers absent from ``previous`` are counted under ``(new)``. Customers
        absent from ``current`` are ignored; they cannot occur when ``current`` is
        computed on the full order history.
    """
    prev = previous.reindex(current.index).fillna(NEW)
    return pd.crosstab(prev.rename("previous"), current.rename("current"))


def top_flows(matrix: pd.DataFrame, limit: int = 10) -> pd.DataFrame:
    """Largest transitions by customer count.

    Args:
        matrix: Output of ``migration_matrix``.
        limit: Number of flows to keep.

    Returns:
        Columns previous, current, customers; ties broken alphabetically.
    """
    flows = matrix.stack().rename("customers").reset_index()
    flows = flows[flows["customers"] > 0]
    flows = flows.sort_values(["customers", "previous", "current"], ascending=[False, True, True])
    return flows.head(limit).reset_index(drop=True)
