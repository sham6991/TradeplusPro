from app.settings import Settings
from backend.contracts.schema import FileType
from backend.core.service_container import ServiceContainer
from backend.modules.schema.service import SchemaService
from tests.phase2_helpers import confirmed_profile


def instrument_report(mapping: dict[str, str], row: dict[str, object]):
    return SchemaService(Settings()).validate_sample(
        [row],
        confirmed_profile(FileType.INSTRUMENT_MASTER, mapping),
        FileType.INSTRUMENT_MASTER,
        source="test",
        historical=False,
    )


def test_missing_tick_size_and_lot_size_block_paper_real() -> None:
    base_mapping = {
        "token": "instrument_token",
        "symbol": "tradingsymbol",
        "type": "instrument_type",
        "segment": "segment",
        "exchange": "exchange",
    }
    row = {
        "token": 1,
        "symbol": "NIFTY26JUN25000CE",
        "type": "CE",
        "segment": "NFO-OPT",
        "exchange": "NFO",
    }
    report = instrument_report(base_mapping, row)
    assert report.can_use_for_paper is False
    assert report.can_use_for_real is False
    assert any(issue.field == "tick_size" for issue in report.errors)
    assert any(issue.field == "lot_size" for issue in report.errors)


def test_schema_safety_gate_blocks_real_and_paper_on_critical() -> None:
    service = SchemaService(Settings())
    report = service.validate_sample(
        [{"Date": "bad", "Open": 1, "High": 2, "Low": 1}],
        confirmed_profile(
            FileType.CANDLE_DATA,
            {"Date": "timestamp", "Open": "open", "High": "high", "Low": "low"},
        ),
        FileType.CANDLE_DATA,
        source="test",
    )
    gates = {gate.gate_name: gate for gate in service.evaluate_safety_gates(report)}
    assert gates["REAL_TRADING"].allowed is False
    assert gates["PAPER_TRADING"].allowed is False
    assert gates["BACKTEST_PREPARATION"].allowed is False


def test_schema_service_registered_and_phase1_safety_still_locked() -> None:
    container = ServiceContainer(Settings())
    assert container.schema_service.get_registry().schema_version == "tradeplus_canonical_v1"
    assert container.settings.real_trading_enabled is False
    paper_status = container.paper_broker_service.get_status()
    assert paper_status.paper_mode_available is True
    assert paper_status.paper_account_active is False
    assert paper_status.real_broker_calls_allowed is False
    backtest_status = container.backtesting_service.get_status()
    assert backtest_status.available is True
    assert backtest_status.real_trading_locked is True
    assert container.broker_execution_service.get_execution_state().real_order_allowed is False
