from datetime import timedelta
from pathlib import Path

import pytest

from backend.contracts.backtest_reports import NoLookaheadViolationType
from backend.contracts.backtesting import (
    BacktestAlignmentRequest,
    BacktestDatasetRegisterRequest,
    BacktestInstrumentRole,
)
from backend.modules.backtesting.historical_clock import BacktestHistoricalClock
from backend.modules.backtesting.no_lookahead import NoLookaheadGuard
from tests.phase6_helpers import (
    BASE_TIME,
    candle,
    phase6_services,
    register_execution,
    register_futures,
)


def test_backtesting_service_and_status_default_safe(tmp_path: Path) -> None:
    service, _ = phase6_services(tmp_path)
    status = service.get_status()
    assert status.available is True
    assert status.real_trading_locked is True
    assert status.paper_state_isolated is True


def test_dataset_registration_requires_canonical_schema(tmp_path: Path) -> None:
    service, _ = phase6_services(tmp_path)
    with pytest.raises(ValueError, match="canonical"):
        service.register_dataset(
            BacktestDatasetRegisterRequest(
                file_name="bad.csv",
                instrument_role=BacktestInstrumentRole.SELECTED_CE_EXECUTION,
                tradingsymbol="NIFTY26JAN25000CE",
                exchange="NFO",
                schema_version="wrong",
                records=[candle(0, symbol="NIFTY26JAN25000CE")],
            )
        )


def test_unknown_dataset_type_rejected(tmp_path: Path) -> None:
    service, _ = phase6_services(tmp_path)
    with pytest.raises(ValueError, match="CANDLE_DATA"):
        service.register_dataset(
            BacktestDatasetRegisterRequest(
                file_name="unknown.csv",
                file_type="UNKNOWN",
                instrument_role=BacktestInstrumentRole.OTHER_CONTEXT,
                tradingsymbol="UNKNOWN",
                exchange="NSE",
                records=[candle(0, symbol="UNKNOWN")],
            )
        )


def test_alignment_exact_execution_and_previous_only_context(tmp_path: Path) -> None:
    service, _ = phase6_services(tmp_path)
    execution = register_execution(service)
    context = register_futures(service)
    report = service.preview_alignment(BacktestAlignmentRequest(dataset_ids=[context, execution]))
    assert report.missing_execution_candles == 0
    assert report.timestamp_alignment_score == 100


def test_alignment_reports_missing_execution_candle(tmp_path: Path) -> None:
    service, _ = phase6_services(tmp_path)
    execution = register_execution(
        service,
        records=[
            candle(0, symbol="NIFTY26JAN25000CE"),
            candle(2, symbol="NIFTY26JAN25000CE"),
        ],
    )
    context = register_futures(service)
    report = service.preview_alignment(BacktestAlignmentRequest(dataset_ids=[context, execution]))
    assert report.missing_execution_candles == 1
    assert report.skipped_decision_points == 1


def test_historical_clock_only_exposes_past_data(tmp_path: Path) -> None:
    service, _ = phase6_services(tmp_path)
    execution = register_execution(service)
    clock = BacktestHistoricalClock(service.datasets, [execution])
    context = clock.context_at(BASE_TIME + timedelta(minutes=1))
    assert len(context.visible_selected_ce_history) == 2
    assert all(
        item.timestamp <= context.decision_time for item in context.visible_selected_ce_history
    )


def test_no_lookahead_guard_detects_future_data() -> None:
    guard = NoLookaheadGuard()
    with pytest.raises(ValueError, match="Future"):
        guard.assert_visible(
            data_timestamp=BASE_TIME + timedelta(minutes=1),
            decision_time=BASE_TIME,
            module="spy_adapter",
        )
    assert guard.violations[0].violation_type is NoLookaheadViolationType.FUTURE_CANDLE_ACCESS
