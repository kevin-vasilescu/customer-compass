from pathlib import Path

import pytest
from typer.testing import CliRunner

from customer_compass.cli import app

runner = CliRunner()


@pytest.fixture(scope="module")
def orders(tmp_path_factory: pytest.TempPathFactory) -> Path:
    out = tmp_path_factory.mktemp("sample")
    assert runner.invoke(app, ["sample", "--customers", "150", "--out", str(out)]).exit_code == 0
    return out / "orders.csv"


def test_version() -> None:
    r = runner.invoke(app, ["--version"])
    assert r.exit_code == 0 and "0.1.0" in r.output


def test_analyze_formats(orders: Path, tmp_path: Path) -> None:
    for fmt, needle in [("md", "# Customer Compass report"), ("json", '"schema_version"'), ("csv", "customer_id")]:
        out = tmp_path / f"r.{fmt}"
        r = runner.invoke(app, ["analyze", str(orders), "--format", fmt, "--out", str(out)])
        assert r.exit_code == 0, r.output
        assert needle in out.read_text(encoding="utf-8")
        assert "@example.com" not in r.output


def test_validate_lists_migrate(orders: Path, tmp_path: Path) -> None:
    assert runner.invoke(app, ["validate", str(orders)]).exit_code == 0
    r = runner.invoke(app, ["lists", str(orders), "--out", str(tmp_path / "l")])
    assert r.exit_code == 0 and (tmp_path / "l" / "lists_index.csv").exists()
    for fmt in ("md", "json", "csv"):
        assert runner.invoke(app, ["migrate", str(orders), "--format", fmt]).exit_code == 0


def test_data_error_exit_1(tmp_path: Path) -> None:
    bad = tmp_path / "bad.csv"
    bad.write_text("order_id,customer_id,order_date,revenue\n1,a,x,y\n", encoding="utf-8")
    r = runner.invoke(app, ["validate", str(bad)])
    assert r.exit_code == 1
    assert "row 2" in r.output
    assert "Traceback" not in r.output


def test_usage_errors_exit_2(orders: Path) -> None:
    assert runner.invoke(app, ["analyze", str(orders), "--as-of", "yesterday"]).exit_code == 2
    assert runner.invoke(app, ["analyze", str(orders), "--default-margin", "0"]).exit_code == 2
    assert runner.invoke(app, ["analyze", str(orders), "--format", "pdf"]).exit_code == 2
    assert runner.invoke(app, ["lists", str(orders), "--out", "x", "--segment", "Nope"]).exit_code == 2
    assert runner.invoke(app, ["analyze", str(orders), "--format", "xlsx"]).exit_code == 2
    assert runner.invoke(app, ["bogus"]).exit_code == 2
