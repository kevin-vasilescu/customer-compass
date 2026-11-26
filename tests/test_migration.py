import pandas as pd

from customer_compass.migration import migration_matrix, top_flows


def test_matrix_and_new_customers() -> None:
    prev = pd.Series({"a": "Lost", "b": "Champions", "d": "Lost"})
    cur = pd.Series({"a": "Lost", "b": "Loyal", "c": "New Customers"})
    m = migration_matrix(prev, cur)
    assert m.loc["Lost", "Lost"] == 1
    assert m.loc["Champions", "Loyal"] == 1
    assert m.loc["(new)", "New Customers"] == 1
    assert m.to_numpy().sum() == 3


def test_top_flows_sorted_and_limited() -> None:
    prev = pd.Series({"a": "Lost", "b": "Lost", "c": "Loyal"})
    cur = pd.Series({"a": "Lost", "b": "Lost", "c": "Champions"})
    flows = top_flows(migration_matrix(prev, cur), 1)
    assert flows.to_dict("records") == [{"previous": "Lost", "current": "Lost", "customers": 2}]
