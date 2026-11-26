from datetime import date

from customer_compass.cadence import cadence


def test_spec_example() -> None:
    # Orders 01-01, 01-11, 02-10: gaps 10 and 30, avg 20. Recency to 04-01 = 50.
    # ratio 50/20 = 2.5, n=3 -> lapse. Expected next = 02-10 + 20 days = 03-02.
    c = cadence(20.0, date(2025, 2, 10), 50, 3)
    assert c.expected_next_order == date(2025, 3, 2)
    assert c.overdue_ratio == 2.5
    assert c.lapse_risk is True


def test_single_order_has_no_cadence() -> None:
    assert cadence(None, date(2025, 1, 1), 5, 1) == (None, None, False)


def test_same_day_orders_gap_zero() -> None:
    c = cadence(0.0, date(2025, 1, 1), 30, 4)
    assert c.overdue_ratio is None
    assert c.lapse_risk is False


def test_ratio_exactly_two_flags_at_min_orders() -> None:
    assert cadence(10.0, date(2025, 1, 1), 20, 3).lapse_risk is True


def test_below_min_orders_not_flagged() -> None:
    assert cadence(10.0, date(2025, 1, 1), 20, 2).lapse_risk is False
