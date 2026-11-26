import pandas as pd

from customer_compass.concentration import pareto_share


def test_spec_example() -> None:
    # Total 1000, k = ceil(0.2*10) = 2, top = (500+300)/1000 = 0.80.
    rev = pd.Series([3, 4, 8, 10, 15, 20, 40, 100, 300, 500], index=[f"c{i}" for i in range(10)])
    k, share, curve = pareto_share(rev, 0.2)
    assert k == 2
    assert share == 0.8
    assert curve[0] == 0.5
    assert curve[-1] == 1.0
    assert curve == sorted(curve)


def test_ceil_not_inflated_by_float_error() -> None:
    k, _, _ = pareto_share(pd.Series(range(1, 16), index=[f"c{i:02d}" for i in range(15)]), 0.2)
    assert k == 3


def test_ties_broken_by_customer_id() -> None:
    k, share, _ = pareto_share(pd.Series([10, 10], index=["b", "a"]), 0.5)
    assert (k, share) == (1, 0.5)


def test_empty() -> None:
    assert pareto_share(pd.Series([], dtype=float)) == (0, None, [])
