from pathlib import Path

import pandas as pd

from customer_compass import AnalysisResult, Config, analyze
from customer_compass.lists import safe_filename, write_lists
from customer_compass.sample_data import generate_orders
from tests.conftest import typed_sample


def _result() -> AnalysisResult:
    return analyze(typed_sample(200, 30, 1))


def test_safe_filename() -> None:
    assert safe_filename("Can't Lose Them") == "can_t_lose_them"
    assert safe_filename("a/b\\c: d") == "a_b_c_d"
    assert safe_filename("Zażółć/gęślą") == "zażółć_gęślą"
    assert safe_filename("///") == "list"


def test_write_lists(tmp_path: Path) -> None:
    res = _result()
    files = write_lists(res.lists(), tmp_path)
    names = {f.name for f in files}
    assert {"lists_index.csv", "lapse_risk.csv"} <= names
    first = pd.read_csv(tmp_path / "champions.csv")
    assert {"customer_email", "customer_name", "suggested_action"} <= set(first.columns)
    assert first["customer_email"].str.endswith("@example.com").all()
    only = tmp_path / "one"
    write_lists(res.lists(), only, "Champions")
    assert {f.name for f in only.iterdir()} == {"champions.csv", "lapse_risk.csv", "lists_index.csv"}


def test_lists_omit_contact_columns_when_absent() -> None:
    orders = typed_sample(50, 12, 1)
    orders["customer_email"] = None
    orders["customer_name"] = None
    lists = analyze(orders).lists()
    assert all("customer_email" not in df.columns for df in lists.values())


def test_reports_never_contain_emails() -> None:
    res = _result()
    assert "@example.com" not in res.to_markdown()
    assert "@example.com" not in res.to_json()
    assert "example.com" not in res.to_markdown()


def test_json_has_no_nan_and_is_valid() -> None:
    import json

    text = _result().to_json()
    assert "NaN" not in text and "Infinity" not in text
    doc = json.loads(text)
    assert doc["schema_version"] == 1
    assert doc["pareto"]["curve"][-1] == 1.0
    assert sum(s["customers"] for s in doc["segments"]) == doc["kpis"]["customers"]


def test_segment_counts_and_revenue_sum() -> None:
    res = analyze(typed_sample(300, 30, 3), Config())
    seg = res.segments()
    assert seg["customers"].sum() == len(res.customers)
    assert abs(seg["revenue"].sum() - res.customers["revenue"].sum()) < 1e-6


def test_sample_is_deterministic_and_fake() -> None:
    a, b = generate_orders(100, 12, 7), generate_orders(100, 12, 7)
    pd.testing.assert_frame_equal(a, b)
    assert a["customer_email"].str.endswith("@example.com").all()
    assert a["channel"].nunique() == 3
    assert a["order_id"].is_unique
