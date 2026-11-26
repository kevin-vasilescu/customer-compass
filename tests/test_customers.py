from datetime import date

import pandas as pd
import pytest

from customer_compass import Config, analyze
from tests.conftest import AS_OF, make_orders


def _rows() -> pd.DataFrame:
    return make_orders([
        ("1", "c1", "2025-01-01", 100.0, 60.0),
        ("2", "c1", "2025-01-11", 50.0, None),
        ("3", "c1", "2025-02-10", 100.0, 60.0),
        ("4", "c2", "2025-03-30", 80.0, None),
    ])


def test_customer_metrics() -> None:
    res = analyze(_rows(), Config(as_of=AS_OF))
    c1 = res.customers.loc["c1"]
    # gp = (100-60) + 50*0.4 + (100-60) = 100; revenue 250; aov 250/3
    assert c1["gross_profit"] == pytest.approx(100)
    assert c1["revenue"] == 250
    assert c1["aov"] == pytest.approx(250 / 3)
    assert c1["recency_days"] == 50
    assert c1["avg_gap_days"] == 20
    assert c1["overdue_ratio"] == 2.5
    assert bool(c1["lapse_risk"]) is True
    assert c1["expected_next_order"] == date(2025, 3, 2)
    c2 = res.customers.loc["c2"]
    assert c2["gross_profit"] == pytest.approx(32)
    assert c2["recency_days"] == 2
    assert pd.isna(c2["avg_gap_days"])


def test_default_as_of_is_latest_order() -> None:
    assert analyze(_rows()).as_of == pd.Timestamp("2025-03-30")


def test_rows_after_as_of_ignored_and_order_on_as_of_counted() -> None:
    res = analyze(_rows(), Config(as_of=date(2025, 3, 30)))
    assert res.customers.loc["c2", "orders"] == 1
    res = analyze(_rows(), Config(as_of=date(2025, 2, 10)))
    assert "c2" not in res.customers.index
    assert res.rows_after_as_of == 1
    assert any("after" in w for w in res.warnings)


def test_nonpositive_revenue_dropped() -> None:
    df = make_orders([("1", "a", "2025-01-01", 10.0, None), ("2", "a", "2025-01-02", 0.0, None),
                      ("3", "b", "2025-01-03", -5.0, None)])
    res = analyze(df)
    assert res.rows_dropped_nonpositive == 2
    assert list(res.customers.index) == ["a"]


def test_negative_gross_profit_allowed() -> None:
    res = analyze(make_orders([("1", "a", "2025-01-01", 10.0, 25.0)]))
    assert res.customers.loc["a", "gross_profit"] == -15


def test_same_day_orders_have_no_overdue_ratio() -> None:
    df = make_orders([("1", "a", "2025-01-01", 10.0, None), ("2", "a", "2025-01-01", 10.0, None),
                      ("3", "a", "2025-01-01", 10.0, None)])
    res = analyze(df, Config(as_of=date(2025, 6, 1)))
    assert res.customers.loc["a", "avg_gap_days"] == 0
    assert pd.isna(res.customers.loc["a", "overdue_ratio"])
    assert not res.customers.loc["a", "lapse_risk"]


def test_single_customer_single_order() -> None:
    res = analyze(make_orders([("1", "a", "2025-01-01", 10.0, None)]))
    row = res.customers.loc["a"]
    assert (row.r_score, row.f_score, row.m_score) == (3, 3, 3)
    assert row.segment == "Potential Loyalist"
    assert row.rfm_code == "333"
    assert any("unreliable" in w for w in res.warnings)


def test_earliest_order_name_used() -> None:
    df = make_orders([("1", "a", "2025-01-01", 10.0, None), ("2", "a", "2025-02-01", 10.0, None)])
    df["customer_name"] = ["Old Name", "New Name"]
    res = analyze(df)
    assert res.customers.loc["a", "customer_name"] == "Old Name"
    assert any("several names" in w for w in res.warnings)


def test_kpis_and_median_gap() -> None:
    k = analyze(_rows(), Config(as_of=AS_OF)).kpis()
    assert k["customers"] == 2
    assert k["orders"] == 4
    assert k["revenue"] == 330
    assert k["repeat_rate"] == 0.5
    assert k["median_days_between_orders"] == 20
    assert k["aov"] == 82.5


def test_order_independent() -> None:
    a = analyze(_rows(), Config(as_of=AS_OF))
    b = analyze(_rows().sample(frac=1, random_state=1), Config(as_of=AS_OF))
    pd.testing.assert_frame_equal(a.customers, b.customers)


def test_invalid_margin() -> None:
    with pytest.raises(ValueError):
        Config(default_margin=0)
