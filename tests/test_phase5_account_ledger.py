from pathlib import Path

import pytest

from backend.contracts.paper_account import PaperAccountStatus, PaperLedgerEventType
from backend.contracts.paper_orders import PaperOrderStatus
from tests.phase5_helpers import entry_request, phase5_services, set_tick


def test_paper_status_default_safe_and_service_registered(tmp_path: Path) -> None:
    _, _, paper = phase5_services(tmp_path)
    status = paper.get_status()
    assert status.paper_mode_available is True
    assert status.paper_account_active is False
    assert status.real_broker_calls_allowed is False
    assert status.real_trading_enabled is False


def test_balance_reset_creates_session_and_ledger(tmp_path: Path) -> None:
    _, _, paper = phase5_services(tmp_path)
    account = paper.reset_account(100000, "Start deterministic paper session", True)
    assert account.status is PaperAccountStatus.ACTIVE
    assert account.paper_account_session_id
    assert paper.get_session() is not None
    assert paper.get_session().locked_settings_snapshot["paper_fill_model"] == "REALISTIC"
    assert [entry.event_type for entry in paper.get_ledger()] == [
        PaperLedgerEventType.PAPER_SESSION_CREATED,
        PaperLedgerEventType.BALANCE_RESET,
    ]


@pytest.mark.parametrize("balance", [0, -1])
def test_non_positive_balance_reset_rejected(tmp_path: Path, balance: float) -> None:
    _, _, paper = phase5_services(tmp_path)
    with pytest.raises(ValueError):
        paper.reset_account(balance, "Invalid reset", True)


def test_reset_requires_confirmation(tmp_path: Path) -> None:
    _, _, paper = phase5_services(tmp_path)
    with pytest.raises(ValueError, match="confirmation"):
        paper.reset_account(100000, "No confirmation", False)


def test_reset_blocked_during_active_trade(tmp_path: Path) -> None:
    _, market, paper = phase5_services(tmp_path)
    paper.reset_account(100000, "Start", True)
    set_tick(market)
    order = paper.submit_paper_order(entry_request())
    assert order.status is PaperOrderStatus.PAPER_ORDER_FILLED
    with pytest.raises(ValueError, match="active"):
        paper.reset_account(200000, "Forbidden active reset", True)
