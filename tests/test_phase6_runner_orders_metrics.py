from pathlib import Path

import pytest

from backend.contracts.backtest_orders import (
    BacktestOrderRole,
    BacktestOrderStatus,
    BacktestSampleQuality,
)
from backend.contracts.backtesting import BacktestStatus, StrategyAdapterType
from tests.phase6_helpers import (
    candle,
    fixture_run_request,
    phase6_services,
    register_execution,
    register_futures,
)


def test_fixture_strategy_marked_test_only_and_clean_run(tmp_path: Path) -> None:
    service, _ = phase6_services(tmp_path)
    ids = [register_futures(service), register_execution(service)]
    result = service.run_backtest(fixture_run_request(ids))
    assert result.session.backtest_id.startswith("BACKTEST_")
    assert result.session.strategy_adapter_type is StrategyAdapterType.FIXTURE_TEST_ONLY
    assert result.session.status is BacktestStatus.COMPLETED_WITH_WARNINGS
    assert result.session.config_snapshot
    assert len(result.trades) == 1
    assert result.trades[0].exit_reason == "TARGET"
    assert result.orders[0].order_role is BacktestOrderRole.ENTRY
    assert result.orders[1].order_role is BacktestOrderRole.PROTECTIVE_SL


def test_buy_limit_not_reached_is_saved_as_missed(tmp_path: Path) -> None:
    service, _ = phase6_services(tmp_path)
    execution = register_execution(
        service,
        records=[
            candle(0, symbol="NIFTY26JAN25000CE"),
            candle(
                1,
                symbol="NIFTY26JAN25000CE",
                open_price=110,
                high=112,
                low=105,
                close=108,
            ),
            candle(2, symbol="NIFTY26JAN25000CE"),
        ],
    )
    result = service.run_backtest(
        fixture_run_request([register_futures(service), execution], entry=100)
    )
    assert not result.trades
    assert len(result.missed_trades) == 1


def test_sl_limit_fill_and_same_candle_adverse_first(tmp_path: Path) -> None:
    service, _ = phase6_services(tmp_path)
    execution = register_execution(
        service,
        records=[
            candle(0, symbol="NIFTY26JAN25000CE"),
            candle(1, symbol="NIFTY26JAN25000CE"),
            candle(
                2,
                symbol="NIFTY26JAN25000CE",
                open_price=100,
                high=115,
                low=82,
                close=90,
            ),
        ],
    )
    result = service.run_backtest(fixture_run_request([register_futures(service), execution]))
    trade = result.trades[0]
    assert trade.exit_reason == "PROTECTIVE_SL"
    assert trade.same_candle_ambiguous is True
    assert trade.same_candle_resolution == "CONSERVATIVE_ADVERSE_FIRST"


def test_sl_limit_gap_through_marks_miss_and_recovery(tmp_path: Path) -> None:
    service, _ = phase6_services(tmp_path)
    execution = register_execution(
        service,
        records=[
            candle(0, symbol="NIFTY26JAN25000CE"),
            candle(1, symbol="NIFTY26JAN25000CE"),
            candle(
                2,
                symbol="NIFTY26JAN25000CE",
                open_price=80,
                high=82,
                low=76,
                close=79,
            ),
        ],
    )
    result = service.run_backtest(fixture_run_request([register_futures(service), execution]))
    assert result.trades[0].sl_limit_missed is True
    assert result.trades[0].exit_reason == "SL_LIMIT_MISSED_RECOVERY"
    assert result.metrics.total_sl_limit_misses == 1
    assert result.orders[-1].status is BacktestOrderStatus.BACKTEST_SL_LIMIT_MISSED


def test_partial_fill_protects_only_filled_quantity(tmp_path: Path) -> None:
    service, _ = phase6_services(tmp_path)
    execution = register_execution(
        service,
        records=[
            candle(0, symbol="NIFTY26JAN25000CE"),
            candle(
                1,
                symbol="NIFTY26JAN25000CE",
                depth={"sell": [{"price": 100, "quantity": 30}]},
            ),
            candle(
                2,
                symbol="NIFTY26JAN25000CE",
                open_price=105,
                high=112,
                low=104,
                close=110,
            ),
        ],
    )
    result = service.run_backtest(fixture_run_request([register_futures(service), execution]))
    assert result.orders[0].status is BacktestOrderStatus.BACKTEST_ORDER_PARTIALLY_FILLED
    assert result.orders[0].filled_quantity == 30
    assert result.orders[1].quantity == 30
    assert result.trades[0].quantity == 30


def test_affordability_skips_without_switching_contract(tmp_path: Path) -> None:
    service, _ = phase6_services(tmp_path)
    ids = [register_futures(service), register_execution(service)]
    request = fixture_run_request(ids)
    request = request.model_copy(update={"initial_balance": 100})
    result = service.run_backtest(request)
    assert not result.trades
    assert result.skipped_setups[0].reason_category == "INSUFFICIENT_BALANCE"


def test_contract_assumptions_charges_net_pnl_equity_and_metrics(tmp_path: Path) -> None:
    service, _ = phase6_services(tmp_path)
    ids = [
        register_futures(service),
        register_execution(service, lot_size=None, tick_size=None),
    ]
    result = service.run_backtest(fixture_run_request(ids))
    assert len(result.assumptions) >= 3
    trade = result.trades[0]
    assert trade.charges > 0
    assert trade.net_pnl < trade.gross_pnl
    assert result.account.current_balance == trade.balance_after
    assert result.equity_curve
    assert result.metrics.win_rate == 100
    assert result.metrics.expectancy == trade.net_pnl
    assert result.reliability.reliability_score > 0


def test_optimistic_fill_and_uploaded_indicators_are_blocked(tmp_path: Path) -> None:
    service, _ = phase6_services(tmp_path)
    ids = [register_futures(service), register_execution(service)]
    request = fixture_run_request(ids).model_copy(update={"use_uploaded_indicators": True})
    with pytest.raises(ValueError, match="indicator"):
        service.run_backtest(request)


def test_module1_module2_placeholder_produces_no_trade(tmp_path: Path) -> None:
    service, _ = phase6_services(tmp_path)
    ids = [register_futures(service), register_execution(service)]
    request = fixture_run_request(ids).model_copy(
        update={
            "strategy_adapter": StrategyAdapterType.MODULE_1_2_REAL,
            "fixture_signals": [],
        }
    )
    result = service.run_backtest(request)
    assert result.trades == []
    assert result.session.strategy_adapter_type is StrategyAdapterType.MODULE_1_2_REAL


def test_valid_sample_classification(tmp_path: Path) -> None:
    service, _ = phase6_services(tmp_path)
    ids = [register_futures(service), register_execution(service)]
    result = service.run_backtest(fixture_run_request(ids))
    assert result.trades[0].sample_quality is BacktestSampleQuality.VALID_SAMPLE
