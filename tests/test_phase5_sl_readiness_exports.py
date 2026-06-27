from pathlib import Path

from openpyxl import load_workbook

from backend.contracts.paper_orders import PaperOrderStatus, PaperTradeState
from backend.contracts.paper_reports import (
    PaperExportRequest,
    PaperStressTestRequest,
    RealReadinessStatus,
)
from tests.phase5_helpers import entry_request, phase5_services, set_tick


def test_sl_trigger_limit_fill_closes_trade(tmp_path: Path) -> None:
    _, market, paper = phase5_services(tmp_path)
    paper.reset_account(100000, "Start", True)
    set_tick(market)
    paper.submit_paper_order(entry_request())
    set_tick(market, last_price=84, bids=((83.75, 75),), asks=((84, 75),))
    triggered = paper.manager.process_open_orders()
    assert any(order.status is PaperOrderStatus.PAPER_SL_TRIGGERED for order in triggered)
    processed = paper.manager.process_open_orders()
    sl = next(
        order for order in processed if order.status is PaperOrderStatus.PAPER_SL_LIMIT_FILLED
    )
    assert sl.average_price >= 83.5
    assert paper.get_trades()[0].state is PaperTradeState.TRADE_CLOSED


def test_sl_limit_miss_enters_recovery_and_reduces_readiness(tmp_path: Path) -> None:
    _, market, paper = phase5_services(tmp_path)
    paper.reset_account(100000, "Start", True)
    set_tick(market)
    paper.submit_paper_order(entry_request())
    set_tick(market, last_price=82, bids=((82, 75),), asks=((82.05, 75),))
    triggered = paper.manager.process_open_orders()
    assert any(order.status is PaperOrderStatus.PAPER_SL_TRIGGERED for order in triggered)
    processed = paper.manager.process_open_orders()
    assert any(order.status is PaperOrderStatus.PAPER_SL_LIMIT_MISSED for order in processed)
    assert paper.get_trades()[0].state is PaperTradeState.SL_RECOVERY_MODE
    assert paper.get_real_readiness().status is not RealReadinessStatus.READY


def test_clean_depth_fill_readiness_can_be_ready(tmp_path: Path) -> None:
    _, market, paper = phase5_services(tmp_path)
    paper.reset_account(100000, "Start", True)
    set_tick(market)
    paper.submit_paper_order(entry_request())
    readiness = paper.get_real_readiness()
    assert readiness.status is RealReadinessStatus.READY
    assert readiness.score >= 85
    assert readiness.reasons


def test_stress_test_is_paper_only_and_impacts_readiness(tmp_path: Path) -> None:
    _, _, paper = phase5_services(tmp_path)
    before = paper.get_real_readiness().score
    result = paper.run_stress_test(
        PaperStressTestRequest(scenario_name="sl_limit_miss", severity=1)
    )
    assert result.mode == "PAPER_STRESS"
    assert "REAL_BROKER_CALLS_DISABLED" in result.safety_blocks_triggered
    assert paper.get_real_readiness().score < before


def test_csv_json_and_excel_exports(tmp_path: Path) -> None:
    _, _, paper = phase5_services(tmp_path)
    paper.reset_account(100000, "Export session", True)
    result = paper.export_reports(PaperExportRequest())
    assert result.success is True
    assert any(path.endswith(".csv") for path in result.files)
    assert any(path.endswith(".json") for path in result.files)
    workbook_path = next(path for path in result.files if path.endswith(".xlsx"))
    workbook = load_workbook(workbook_path, read_only=True)
    assert {
        "Summary",
        "Trades",
        "Orders",
        "Ledger",
        "Charges",
        "Rejected Orders",
        "Missed Trades",
        "Risk Metrics",
        "Real Readiness",
        "Settings",
        "Audit Log",
    }.issubset(workbook.sheetnames)
    workbook.close()
    assert all(str(tmp_path) in path for path in result.files)
