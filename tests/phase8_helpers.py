from datetime import UTC, date, datetime, timedelta
from pathlib import Path

from app.settings import Settings
from backend.contracts.backtesting import CanonicalCandle
from backend.contracts.market_behaviour import (
    BiasDirection,
    BiasStrength,
    MarketBehaviourDecision,
)
from backend.contracts.market_data import (
    CanonicalInstrument,
    CanonicalTick,
    FreshnessStatus,
    MarketDataSourceMode,
)
from backend.contracts.trade_strategy import TradeMode, TradeStrategyContext
from backend.core.audit import AuditService
from backend.core.enums import (
    AppMode,
    DataQualityStatus,
    TradePermission,
    TradeSide,
)
from backend.modules.market_behaviour.service import MarketBehaviourService
from backend.modules.schema.service import SchemaService
from backend.modules.trade_strategy.service import TradeStrategyService
from tests.phase4_helpers import phase4_services

NOW = datetime(2026, 6, 18, 10, 0, tzinfo=UTC)


def candle(
    minute: int,
    close: float,
    *,
    symbol: str = "NIFTY26JUN25000CE",
    instrument_type: str = "CE",
) -> CanonicalCandle:
    return CanonicalCandle(
        timestamp=NOW + timedelta(minutes=minute),
        open=close - 1,
        high=close + 1,
        low=close - 2,
        close=close,
        volume=1000 + minute,
        oi=5000,
        instrument_token=2001,
        tradingsymbol=symbol,
        exchange="NFO",
        segment="NFO-OPT",
        instrument_type=instrument_type,
        timeframe="1m",
        source="TEST",
        data_quality=DataQualityStatus.GOOD,
        candle_quality="GOOD",
        best_bid=close - 0.05,
        best_ask=close + 0.05,
        spread=0.1,
        spread_percent=0.1,
        exchange_timestamp=NOW + timedelta(minutes=minute),
    )


def ready_market(
    permission: TradePermission = TradePermission.READY_CE,
    *,
    playbook: str = "OR_BREAKOUT_CONTINUATION",
    quality: DataQualityStatus = DataQualityStatus.GOOD,
) -> MarketBehaviourDecision:
    side = TradeSide.PE if permission in {
        TradePermission.READY_PE,
        TradePermission.WATCH_PE,
    } else TradeSide.CE
    return MarketBehaviourDecision(
        source_mode="MANUAL_TEST",
        market_state="ANALYZED",
        market_regime="BREAKOUT",
        market_sub_regime="OR_BREAKOUT",
        active_playbook=playbook,
        playbook_permission="ALLOWED",
        preferred_side=side,
        trade_permission=permission,
        raw_confidence_score=90,
        confidence_cap=95,
        final_confidence_score=90,
        bias_direction=BiasDirection.PE if side is TradeSide.PE else BiasDirection.CE,
        bias_strength=BiasStrength.STRONG,
        data_quality_status=quality,
        data_quality_score=95,
        ready_reasons=["Closed-candle breakout confirmed.", "Breadth aligned."],
        confirmation_requirements=["Premium expansion."],
    )


def context(
    *,
    permission: TradePermission = TradePermission.READY_CE,
    selected_side: TradeSide = TradeSide.CE,
    mode: TradeMode = TradeMode.SCALPING,
    with_contract: bool = True,
    spread_percent: float = 0.1,
    quality: DataQualityStatus = DataQualityStatus.GOOD,
    playbook: str = "OR_BREAKOUT_CONTINUATION",
) -> TradeStrategyContext:
    option_candles = (candle(-2, 97), candle(-1, 99), candle(0, 101))
    futures = tuple(
        candle(
            index - 3,
            25000 + index * 10,
            symbol="NIFTY26JUNFUT",
            instrument_type="FUT",
        )
        for index in range(4)
    )
    symbol = (
        "NIFTY26JUN25000CE"
        if selected_side is TradeSide.CE
        else "NIFTY26JUN25000PE"
    )
    instrument_type = selected_side.value
    tick = CanonicalTick(
        instrument_token=2001,
        tradingsymbol=symbol,
        exchange="NFO",
        segment="NFO-OPT",
        instrument_type=instrument_type,
        last_price=101,
        best_bid=100.95,
        best_ask=101.05,
        spread=0.1,
        spread_percent=spread_percent,
        last_trade_time=NOW,
        exchange_timestamp=NOW,
        local_received_timestamp=NOW,
        source="TEST",
        source_mode=MarketDataSourceMode.MANUAL_TEST,
        freshness_status=FreshnessStatus.LIVE_FRESH,
        quality_score=95,
    )
    instrument = (
        CanonicalInstrument(
            instrument_token=2001,
            tradingsymbol=symbol,
            exchange="NFO",
            segment="NFO-OPT",
            instrument_type=instrument_type,
            expiry=date(2026, 12, 31),
            strike=25000,
            tick_size=0.05,
            lot_size=75,
            is_active=True,
        )
        if with_contract
        else None
    )
    return TradeStrategyContext(
        source_mode="MANUAL_TEST",
        app_mode=AppMode.DRY_RUN,
        selected_mode=mode,
        selected_side=selected_side,
        selected_lots=2,
        market_decision=ready_market(
            permission, playbook=playbook, quality=quality
        ),
        selected_contract=instrument,
        selected_tick=tick,
        selected_candles=option_candles,
        futures_candles=futures,
        evaluation_time=NOW,
        manual_entry_trigger=101,
    )


def service(tmp_path: Path) -> TradeStrategyService:
    settings = Settings(environment="test")
    audit = AuditService(max_events=200)
    connection, market = phase4_services(tmp_path)
    schema = SchemaService(settings)
    behaviour = MarketBehaviourService(settings, market, schema, connection, audit)
    return TradeStrategyService(
        settings, behaviour, market, connection, schema, audit
    )
