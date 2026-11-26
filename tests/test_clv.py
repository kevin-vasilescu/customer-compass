import pytest

from customer_compass.clv import expected_lifetime, predicted_clv, retention


def test_spec_example() -> None:
    # 80 of 200 retained: 0.40, churn 0.60, lifetime 1/0.6 = 1.6667; 60000/120 = 500; 500*1.6667 = 833.33.
    a = {f"a{i}" for i in range(200)}
    b = {f"a{i}" for i in range(80)} | {f"n{i}" for i in range(40)}
    r = retention(a, b)
    assert r == 0.4
    life = expected_lifetime(r)
    assert life == pytest.approx(1.6667, abs=1e-4)
    assert predicted_clv(500.0, life) == pytest.approx(833.33, abs=0.01)


def test_cap() -> None:
    # retention 0.95, churn 0.05 -> 20 years, capped at 10.
    assert expected_lifetime(0.95, 10) == 10


def test_retention_extremes() -> None:
    assert retention({"a"}, {"b"}) == 0
    assert retention({"a"}, {"a", "b"}) == 1
    assert expected_lifetime(1.0, 10) == 10
    assert expected_lifetime(0.0, 10) == 1


def test_empty_window() -> None:
    assert retention(set(), {"a"}) is None
    assert predicted_clv(None, 2.0) is None
