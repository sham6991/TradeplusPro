from pathlib import Path

from openpyxl import load_workbook

from tests.phase6_helpers import (
    fixture_run_request,
    phase6_services,
    register_execution,
    register_futures,
)


def test_exports_create_csv_excel_json_and_required_sheets(tmp_path: Path) -> None:
    service, _ = phase6_services(tmp_path)
    ids = [register_futures(service), register_execution(service)]
    run = service.run_backtest(fixture_run_request(ids))
    result = service.export_run(run.session.backtest_id)
    assert result.success is True
    assert any(path.endswith(".csv") for path in result.files)
    assert any(path.endswith(".json") for path in result.files)
    workbook_path = next(path for path in result.files if path.endswith(".xlsx"))
    workbook = load_workbook(workbook_path, read_only=True)
    assert {
        "Summary",
        "Metrics",
        "Trades",
        "Orders",
        "Equity Curve",
        "Drawdown",
        "Skipped Setups",
        "Missed Trades",
        "Invalid Samples",
        "No-Lookahead Violations",
        "Assumptions",
        "Reliability",
        "Settings",
        "Audit Log",
    }.issubset(workbook.sheetnames)
    workbook.close()
    assert all(str(tmp_path) in path for path in result.files)


def test_backtest_does_not_mutate_paper_account(tmp_path: Path) -> None:
    service, paper = phase6_services(tmp_path)
    paper.reset_account(123456, "Isolation baseline", True)
    before = paper.get_account()
    ids = [register_futures(service), register_execution(service)]
    service.run_backtest(fixture_run_request(ids))
    assert paper.get_account() == before


def test_backtest_code_has_no_real_order_methods() -> None:
    root = Path(__file__).resolve().parents[1]
    source = "\n".join(
        path.read_text(encoding="utf-8")
        for path in (root / "backend" / "modules" / "backtesting").glob("*.py")
    )
    assert ".place_order(" not in source
    assert ".modify_order(" not in source
    assert ".cancel_order(" not in source
