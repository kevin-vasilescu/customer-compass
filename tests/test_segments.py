import pytest

from customer_compass.segments import SEGMENT_ACTIONS, SEGMENT_ORDER, assign_segment


@pytest.mark.parametrize(
    ("r", "f", "m", "n", "expected"),
    [
        (5, 5, 5, 9, "Champions"),
        (3, 4, 4, 9, "Loyal"),
        (2, 5, 4, 9, "Can't Lose Them"),
        (5, 1, 3, 1, "New Customers"),
        (4, 3, 3, 4, "Potential Loyalist"),
        (3, 2, 2, 2, "Promising"),
        (2, 3, 4, 4, "At Risk"),
        (2, 1, 2, 2, "About to Sleep"),
        (1, 2, 3, 2, "Hibernating"),
        (1, 1, 1, 1, "Lost"),
        (1, 4, 4, 9, "Can't Lose Them"),
    ],
)
def test_worked_examples(r: int, f: int, m: int, n: int, expected: str) -> None:
    assert assign_segment(r, f, m, n) == expected


def test_total_function_over_all_inputs() -> None:
    seen = set()
    fm_values = set()
    for r in range(1, 6):
        for f in range(1, 6):
            for m in range(1, 6):
                for n in (1, 2):
                    seen.add(assign_segment(r, f, m, n))
                    fm_values.add((f + m) / 2)
    assert fm_values == {1 + 0.5 * i for i in range(9)}
    assert seen <= set(SEGMENT_ORDER)
    assert seen == set(SEGMENT_ORDER)


def test_actions_cover_all_segments() -> None:
    assert set(SEGMENT_ACTIONS) == set(SEGMENT_ORDER)
