from datetime import date

import pytest

from customer_compass import Config, analyze
from tests.conftest import make_orders

CFG = Config(as_of=date(2025, 1, 31), retention_window_days=10)


def test_retention_and_clv_end_to_end() -> None:
    # w=10: A=(Jan11, Jan21], B=(Jan21, Jan31]. A={a,b,d}; B={a,c}; retained {a}.
    # retention 1/3, churn 2/3, lifetime 1.5. GP in B: a 100-40=60, c 50*0.4=20 -> 80; /2 = 40; CLV = 60.
    df = make_orders([
        ("1", "a", "2025-01-15", 10.0, None),
        ("2", "b", "2025-01-16", 10.0, None),
        ("3", "d", "2025-01-12", 10.0, None),
        ("4", "a", "2025-01-25", 100.0, 40.0),
        ("5", "c", "2025-01-28", 50.0, None),
    ])
    r = analyze(df, CFG).retention_info
    assert r.retention == pytest.approx(1 / 3)
    assert r.expected_lifetime_years == pytest.approx(1.5)
    assert r.annual_gp_per_active == pytest.approx(40)
    assert r.predicted_clv == pytest.approx(60)


def test_short_history_gives_none() -> None:
    df = make_orders([("1", "a", "2025-01-15", 10.0, None), ("2", "a", "2025-01-25", 10.0, None)])
    res = analyze(df, CFG)
    assert res.retention_info.retention is None
    assert any("shorter" in w for w in res.warnings)


def test_migration_marks_new_customers() -> None:
    df = make_orders([("1", "a", "2025-01-01", 10.0, None), ("2", "b", "2025-01-30", 10.0, None)])
    mig = analyze(df, Config(as_of=date(2025, 1, 31))).migration(10)
    assert mig["previous_date"] == "2025-01-21"
    assert mig["matrix"].loc["(new)"].sum() == 1
    assert mig["matrix"].to_numpy().sum() == 2
