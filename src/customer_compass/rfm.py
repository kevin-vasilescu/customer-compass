"""Mid-rank percentile RFM scoring."""

from __future__ import annotations

import pandas as pd


def mid_rank_scores(values: pd.Series, bins: int = 5, higher_is_better: bool = True) -> pd.Series:
    """Score values from 1 (worst) to ``bins`` (best) with mid-rank percentiles.

    For each value, ``p = (W + 0.5 * E) / N`` where ``W`` counts customers strictly
    worse and ``E`` counts customers with an equal value (itself included). The
    score is ``min(bins, floor(p * bins) + 1)``. Integer arithmetic avoids
    floating-point errors at bin edges.

    Args:
        values: One metric value per customer.
        bins: Number of score levels.
        higher_is_better: ``False`` for metrics such as recency, where larger is worse.

    Returns:
        Integer scores with the same index as ``values``.
    """
    n = len(values)
    if n == 0:
        return pd.Series([], index=values.index, dtype="int64")
    key = values if higher_is_better else -values
    worse = key.rank(method="min").astype("int64") - 1
    equal = key.map(key.value_counts()).astype("int64")
    scores = ((2 * worse + equal) * bins) // (2 * n) + 1
    return scores.clip(upper=bins).astype("int64")
