from backend.contracts import (
    AuditEvent,
    BrokerExecutionState,
    BrokerOrderIntent,
    CanonicalCandle,
    CanonicalInstrument,
    CanonicalOrder,
    CanonicalTick,
    CanonicalTradeResult,
    ConnectionPermissionMatrix,
    MarketBehaviourDecision,
    SettingsRegistryEntry,
    TradeStrategyDecision,
)
from backend.core.enums import (
    AppMode,
    DangerLevel,
    DataQualityStatus,
    SafetyLevel,
    TradePermission,
    TradeSide,
)
from backend.core.time_utils import utc_now


def test_contract_models_import_and_safe_placeholders() -> None:
    now = utc_now()
    assert MarketBehaviourDecision().trade_permission is TradePermission.NO_TRADE
    assert TradeStrategyDecision().side is TradeSide.NONE
    assert BrokerExecutionState().real_order_allowed is False
    assert ConnectionPermissionMatrix().zerodha_connected is False

    intent = BrokerOrderIntent(
        trade_id="T1",
        order_role="ENTRY",
        tradingsymbol="NIFTY26JUN25000CE",
        exchange="NFO",
        transaction_type="BUY",
        quantity=75,
    )
    assert intent.dry_run_only is True

    tick = CanonicalTick(exchange="NFO", tradingsymbol="NIFTY26JUN25000CE")
    assert tick.instrument_key == "NFO:NIFTY26JUN25000CE"
    assert tick.last_price is None

    instrument = CanonicalInstrument(
        tradingsymbol="NIFTY26JUN25000CE",
        tick_size=0.05,
        lot_size=75,
        instrument_type="CE",
        segment="NFO-OPT",
        exchange="NFO",
    )
    assert instrument.instrument_key == "NFO:NIFTY26JUN25000CE"

    candle = CanonicalCandle(
        timestamp=now,
        open=1,
        high=1,
        low=1,
        close=1,
        volume=0,
        tradingsymbol="NIFTY26JUN25000CE",
        exchange="NFO",
        timeframe="minute",
        source="TEST",
    )
    assert candle.data_quality is DataQualityStatus.UNAVAILABLE

    order = CanonicalOrder(
        trade_id="T1",
        order_role="ENTRY",
        tradingsymbol="NIFTY26JUN25000CE",
        exchange="NFO",
        transaction_type="BUY",
        order_type="LIMIT",
        product="NRML",
        variety="regular",
        quantity=75,
        status="CREATED",
        source_mode=AppMode.DRY_RUN,
    )
    assert order.broker_order_id is None

    result = CanonicalTradeResult(
        trade_id="T1",
        mode=AppMode.DRY_RUN,
        tradingsymbol="NIFTY26JUN25000CE",
    )
    assert result.trade_quality_grade == "NO_TRADE"

    setting = SettingsRegistryEntry(
        setting_key="real_trading_enabled",
        display_name="Real Trading Enabled",
        category="safety",
        description="Locked.",
        default_value=False,
        current_value=False,
        danger_level=DangerLevel.DANGEROUS,
    )
    assert setting.current_value is False

    event = AuditEvent(
        event_id="E1",
        module="test",
        event_type="TEST",
        severity=SafetyLevel.INFO,
        message="Safe test event.",
    )
    assert event.contains_sensitive_data is False
