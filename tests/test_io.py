from pathlib import Path

import pandas as pd
import pytest

from customer_compass import DataError, load_orders

HEADER = "order_id,customer_id,order_date,revenue,cost\n"


def write(tmp_path: Path, text: str) -> Path:
    p = tmp_path / "o.csv"
    p.write_text(text, encoding="utf-8")
    return p


def test_valid_file_and_datetime_truncation(tmp_path: Path) -> None:
    df = load_orders(write(tmp_path, HEADER + "1,a,2025-01-02T10:30:00,10.5,4\n2,b,2025-01-03 08:00,5,\n"))
    assert df["order_date"].tolist() == [pd.Timestamp("2025-01-02"), pd.Timestamp("2025-01-03")]
    assert df["cost"].isna().tolist() == [False, True]


def test_missing_file(tmp_path: Path) -> None:
    with pytest.raises(DataError, match="not found"):
        load_orders(tmp_path / "nope.csv")


def test_empty_file(tmp_path: Path) -> None:
    with pytest.raises(DataError, match="empty"):
        load_orders(write(tmp_path, ""))


def test_header_only(tmp_path: Path) -> None:
    with pytest.raises(DataError, match="no data rows"):
        load_orders(write(tmp_path, HEADER))


def test_missing_columns(tmp_path: Path) -> None:
    with pytest.raises(DataError, match="missing required columns: revenue"):
        load_orders(write(tmp_path, "order_id,customer_id,order_date\n1,a,2025-01-01\n"))


def test_row_numbered_errors(tmp_path: Path) -> None:
    text = HEADER + "1,a,2025-01-01,10,\n1,b,notadate,x,-3\n,c,2025-01-01,5,abc\n3,,2025-01-01,5,\n"
    with pytest.raises(DataError) as exc:
        load_orders(write(tmp_path, text))
    p = exc.value.problems
    assert "row 3: duplicate order_id '1'" in p
    assert "row 3: unparsable order_date (expected YYYY-MM-DD)" in p
    assert "row 3: revenue is not a number" in p
    assert "row 3: cost is negative" in p
    assert "row 4: empty order_id" in p
    assert "row 4: cost is not a number" in p
    assert "row 5: empty customer_id" in p
