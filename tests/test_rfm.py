import pandas as pd

from customer_compass.rfm import mid_rank_scores


def test_spec_frequency_example() -> None:
    # N=10. Value 1: W=0,E=6,p=0.30 -> 2. Value 2: W=6,E=2,p=0.70 -> 4.
    # Value 3: W=8,E=1,p=0.85 -> 5. Value 5: W=9,E=1,p=0.95 -> 5.
    s = pd.Series([1, 1, 1, 1, 1, 1, 2, 2, 3, 5])
    assert mid_rank_scores(s, 5).tolist() == [2] * 6 + [4, 4, 5, 5]


def test_all_equal_scores_three() -> None:
    assert mid_rank_scores(pd.Series([7, 7, 7, 7]), 5).tolist() == [3, 3, 3, 3]


def test_single_customer_scores_three() -> None:
    assert mid_rank_scores(pd.Series([42.0]), 5).tolist() == [3]


def test_recency_larger_is_worse() -> None:
    # N=2: most recent (1 day): W=1,E=1,p=0.75 -> 4. Older (9 days): W=0,E=1,p=0.25 -> 2.
    assert mid_rank_scores(pd.Series([1, 9]), 5, higher_is_better=False).tolist() == [4, 2]


def test_empty() -> None:
    assert mid_rank_scores(pd.Series([], dtype=float)).empty
