from datetime import UTC, date, datetime, timedelta
from pathlib import Path

from app.settings import Settings
from backend.contracts.backtesting import CanonicalCandle, HistoricalDecisionContext
from backend.contracts.market_context import (
    EventRiskLevel,
    ManualBreadthInput,
    ManualSectorInput,
    MarketBehaviourSampleRequest,
)
from backend.core.audit import AuditService
from backend.core.enums import DataQualityStatus, TradePermission, TradeSide
from backend.core.security import PassthroughTestProtector
from backend.core.service_container import ServiceContainer
from backend.modules.connection.adapters import FakeZerodhaClientAdapter
from backend.modules.connection.service import ConnectionService
from backend.modules.market_behaviour.service import MarketBehaviourService
from backend.modules.schema.service import SchemaService
from tests.phase4_helpers import phase4_services

BASE_TIME = datetime(2026, 1, 5, 3, 45, tzinfo=UTC)


def _candle(
    minute: int,
    open_price: float,
    high: float,
    low: float,
    close: float,
) -> CanonicalCandle:
    return CanonicalCandle(
        timestamp=BASE_TIME + timedelta(minutes=minute),
        open=open_price,
        high=high,
        low=low,
        close=close,
        volume=1000,
        oi=500,
        instrument_token=256265,
        tradingsymbol="NIFTY26JANFUT",
        exchange="NFO",
        segment="NFO-FUT",
        instrument_type="FUT",
        timeframe="1m",
        source="TEST_CANONICAL",
        data_quality=DataQualityStatus.GOOD,
        candle_quality="VALID",
    )


def _directional_candles(side: TradeSide = TradeSide.CE) -> list[CanonicalCandle]:
    sign = 1 if side is TradeSide.CE else -1
    candles = []
    for minute in range(15):
        center = 100 + sign * minute * 0.02
        candles.append(
            _candle(
                minute,
                center,
                100.8 + sign * minute * 0.01,
                99.7 + sign * minute * 0.01,
                center + sign * 0.01,
            )
        )
    if side is TradeSide.CE:
        post = [
            (100.7, 101.1, 100.6, 101.0),
            (101.0, 101.35, 100.95, 101.25),
            (101.4, 101.5, 101.1, 101.2),
        ]
    else:
        post = [
            (99.7, 99.8, 99.2, 99.3),
            (99.3, 99.35, 98.9, 99.0),
            (98.8, 99.0, 98.6, 98.9),
        ]
    candles.extend(
        _candle(minute, open_price, high, low, close)
        for minute, (open_price, high, low, close) in enumerate(post, start=15)
    )
    return candles


def _service(tmp_path: Path) -> MarketBehaviourService:
    settings = Settings(environment="test")
    audit = AuditService(max_events=100)
    connection = ConnectionService(
        settings,
        audit,
        adapter=FakeZerodhaClientAdapter(),
        protector=PassthroughTestProtector(),
        project_root=tmp_path,
    )
    _, market = phase4_services(tmp_path)
    return MarketBehaviourService(
        settings,
        market,
        SchemaService(settings),
        connection,
        audit,
    )


def _request(
    *,
    side: TradeSide = TradeSide.CE,
    source_mode: str = "MANUAL_TEST",
    data_quality: float = 95,
    event: EventRiskLevel = EventRiskLevel.NONE,
    breadth: bool = True,
    sectors: bool = True,
) -> MarketBehaviourSampleRequest:
    positive = side is TradeSide.CE
    return MarketBehaviourSampleRequest(
        source_mode=source_mode,
        evaluation_time=BASE_TIME + timedelta(minutes=20),
        futures_candles=_directional_candles(side),
        data_quality_score=data_quality,
        freshness_status="LIVE_FRESH",
        previous_day_high=101,
        previous_day_low=99,
        previous_day_close=100,
        vwap=100.2 if positive else 99.8,
        breadth=(
            ManualBreadthInput(
                advancing_count=40 if positive else 10,
                declining_count=10 if positive else 40,
            )
            if breadth
            else None
        ),
        sectors=(
            ManualSectorInput(
                sector_alignment_score=50 if positive else -50,
                banknifty_confirming=True,
            )
            if sectors
            else None
        ),
        event_risk_level=event,
        selected_option_expiry=date(2026, 1, 29),
    )


def test_clean_breakout_and_breakdown_produce_permission_only_ready(
    tmp_path: Path,
) -> None:
    ce = _service(tmp_path).evaluate_sample(_request())
    pe = _service(tmp_path).evaluate_sample(_request(side=TradeSide.PE))

    assert ce.trade_permission is TradePermission.READY_CE
    assert ce.preferred_side is TradeSide.CE
    assert ce.market_regime == "BREAKOUT"
    assert ce.active_playbook == "OR_BREAKOUT_CONTINUATION"
    assert pe.trade_permission is TradePermission.READY_PE
    assert pe.preferred_side is TradeSide.PE
    assert pe.market_regime == "BREAKDOWN"
    assert pe.active_playbook == "OR_BREAKDOWN_CONTINUATION"
    for result in (ce, pe):
        payload = result.model_dump(mode="json")
        assert "entry_price" not in payload
        assert "stop_loss" not in payload
        assert "target" not in payload
        assert "quantity" not in payload


def test_data_event_and_replay_gates_prevent_ready(tmp_path: Path) -> None:
    service = _service(tmp_path)
    weak_data = service.evaluate_sample(_request(data_quality=60))
    assert weak_data.trade_permission is TradePermission.NO_TRADE
    assert weak_data.readiness_blocks

    extreme_event = _service(tmp_path).evaluate_sample(_request(event=EventRiskLevel.EXTREME))
    assert extreme_event.trade_permission is TradePermission.NO_TRADE
    assert extreme_event.event_risk_context["blocks_all_trades"] is True

    replay = _service(tmp_path).evaluate_sample(_request(source_mode="FAKE_REPLAY"))
    assert replay.trade_permission is TradePermission.WATCH_CE
    assert replay.final_confidence_score <= 70
    assert any("Replay" in warning for warning in replay.warnings)


def test_missing_confirmation_inputs_cap_permission_at_watch(tmp_path: Path) -> None:
    result = _service(tmp_path).evaluate_sample(_request(breadth=False, sectors=False))
    assert result.trade_permission is TradePermission.WATCH_CE
    assert result.final_confidence_score <= 70
    assert result.breadth_context["breadth_available"] is False
    assert result.sector_leadership_context["leadership_available"] is False


def test_failed_break_is_classified_as_trap_and_not_ready(tmp_path: Path) -> None:
    request = _request()
    candles = list(request.futures_candles)
    candles[-1] = _candle(17, 101.1, 101.5, 100.5, 100.7)
    trapped = _service(tmp_path).evaluate_sample(
        request.model_copy(update={"futures_candles": candles})
    )
    assert trapped.trade_permission is TradePermission.NO_TRADE
    assert trapped.market_regime == "TRAP"
    assert trapped.trap_context["trap_detected"] is True
    assert trapped.trap_context["trap_type"] == "BULL_TRAP"


def test_historical_adapter_uses_only_visible_rows(tmp_path: Path) -> None:
    visible = tuple(_directional_candles())
    future = _candle(99, 500, 510, 490, 505)
    context = HistoricalDecisionContext(
        decision_time=BASE_TIME + timedelta(minutes=20),
        visible_futures_history=visible,
        latest_futures_candle=visible[-1],
        context_quality=95,
    )
    service = _service(tmp_path)
    result = service.evaluate_historical(context)

    assert result.source_mode == "BACKTEST"
    assert service.get_latest_context().futures_1m_candles == visible
    assert future not in service.get_latest_context().futures_1m_candles
    assert (
        max(candle.timestamp for candle in service.get_latest_context().futures_1m_candles)
        <= context.decision_time
    )


def test_market_behaviour_source_has_no_broker_or_paper_order_calls() -> None:
    source = Path("backend/modules/market_behaviour")
    combined = "\n".join(path.read_text(encoding="utf-8") for path in source.glob("*.py"))
    forbidden = (
        ".place_order(",
        ".modify_order(",
        ".cancel_order(",
        "submit_paper_order(",
        "get_margins(",
    )
    assert not any(token in combined for token in forbidden)


def test_market_behaviour_service_registered() -> None:
    container = ServiceContainer(Settings(environment="test"))
    assert container.market_behaviour_service is not None
    assert container.market_behaviour_service.get_status().order_actions_available is False
    container.market_data_service.shutdown()


def test_no_data_and_stale_data_return_no_trade(tmp_path: Path) -> None:
    no_data = _service(tmp_path).evaluate_sample(
        MarketBehaviourSampleRequest(
            evaluation_time=BASE_TIME + timedelta(minutes=20),
            futures_candles=[],
        )
    )
    stale_request = _request().model_copy(update={"freshness_status": "LIVE_STALE_UNEXPECTED"})
    stale = _service(tmp_path).evaluate_sample(stale_request)
    assert no_data.trade_permission is TradePermission.NO_TRADE
    assert stale.trade_permission is TradePermission.NO_TRADE


def test_market_closed_and_weekend_return_no_trade(tmp_path: Path) -> None:
    after_close = _request().model_copy(
        update={"evaluation_time": datetime(2026, 1, 5, 11, 0, tzinfo=UTC)}
    )
    weekend = _request().model_copy(
        update={"evaluation_time": datetime(2026, 1, 10, 4, 5, tzinfo=UTC)}
    )
    assert (
        _service(tmp_path).evaluate_sample(after_close).trade_permission is TradePermission.NO_TRADE
    )
    assert _service(tmp_path).evaluate_sample(weekend).trade_permission is TradePermission.NO_TRADE


def test_opening_range_incomplete_blocks_ready(tmp_path: Path) -> None:
    request = _request().model_copy(
        update={
            "evaluation_time": BASE_TIME + timedelta(minutes=8),
            "futures_candles": _directional_candles()[:8],
        }
    )
    result = _service(tmp_path).evaluate_sample(request)
    assert result.trade_permission not in {
        TradePermission.READY_CE,
        TradePermission.READY_PE,
    }
    assert "Opening range is incomplete." in result.confidence_cap_reasons


def test_low_candle_quality_caps_confidence(tmp_path: Path) -> None:
    candles = _directional_candles()
    candles[-1] = candles[-1].model_copy(update={"candle_quality": "WEAK"})
    result = _service(tmp_path).evaluate_sample(
        _request().model_copy(update={"futures_candles": candles})
    )
    assert result.trade_permission is TradePermission.WATCH_CE
    assert result.final_confidence_score <= 70


def test_high_event_and_late_expiry_prevent_ready(tmp_path: Path) -> None:
    high = _service(tmp_path).evaluate_sample(_request(event=EventRiskLevel.HIGH))
    late_expiry = _service(tmp_path).evaluate_sample(
        _request().model_copy(
            update={
                "evaluation_time": datetime(2026, 1, 5, 9, 0, tzinfo=UTC),
                "selected_option_expiry": date(2026, 1, 5),
            }
        )
    )
    assert high.trade_permission is TradePermission.WATCH_CE
    assert high.final_confidence_score <= 60
    assert late_expiry.trade_permission is TradePermission.WATCH_CE
    assert late_expiry.expiry_theta_context["late_day_decay_risk"] is True


def test_extended_impulse_triggers_no_chase_and_pullback_reason(
    tmp_path: Path,
) -> None:
    candles = _directional_candles()[:15]
    candles.extend(
        [
            _candle(15, 100.5, 101.3, 100.4, 101.2),
            _candle(16, 101.2, 102.1, 101.1, 102.0),
            _candle(17, 102.0, 103.2, 101.9, 103.0),
        ]
    )
    result = _service(tmp_path).evaluate_sample(
        _request().model_copy(update={"futures_candles": candles})
    )
    assert result.trade_permission is TradePermission.WATCH_CE
    assert result.no_chase_context["no_chase_triggered"] is True
    assert result.no_chase_context["pullback_required"] is True
    assert "pullback" in result.no_chase_context["reason_summary"][0].lower()


def test_bias_lock_prevents_flip_and_trap_clears_lock(tmp_path: Path) -> None:
    service = _service(tmp_path)
    first = service.evaluate_sample(_request())
    opposite = service.evaluate_sample(_request(side=TradeSide.PE))
    assert first.bias_locked is True
    assert opposite.trade_permission is not TradePermission.READY_PE
    assert opposite.bias_direction.value == "CONFLICTED"

    trapped_request = _request()
    candles = list(trapped_request.futures_candles)
    candles[-1] = _candle(17, 101.1, 101.5, 100.5, 100.7)
    trapped = service.evaluate_sample(
        trapped_request.model_copy(update={"futures_candles": candles})
    )
    assert trapped.bias_locked is False


def test_ready_permission_expires_after_configured_age(tmp_path: Path) -> None:
    service = _service(tmp_path)
    ready = service.evaluate_sample(_request())
    later = service.evaluate_sample(
        _request().model_copy(update={"evaluation_time": BASE_TIME + timedelta(minutes=26)})
    )
    assert ready.trade_permission is TradePermission.READY_CE
    assert later.trade_permission is TradePermission.WAIT
    assert later.bias_decay_status.value == "EXPIRED"


def test_reasoning_is_complete_for_ready_watch_and_no_trade(tmp_path: Path) -> None:
    service = _service(tmp_path)
    ready = service.evaluate_sample(_request())
    ready_reasoning = service.get_latest_reasoning()
    watch = service.evaluate_sample(_request(breadth=False, sectors=False))
    watch_reasoning = service.get_latest_reasoning()
    blocked = service.evaluate_sample(_request(data_quality=50))
    blocked_reasoning = service.get_latest_reasoning()
    assert ready.user_explanation
    assert ready.confirmation_requirements
    assert ready_reasoning.top_positive_factors
    assert watch.trade_permission is TradePermission.WATCH_CE
    assert watch_reasoning.cap_reasons
    assert blocked.trade_permission is TradePermission.NO_TRADE
    assert blocked_reasoning.block_reasons
