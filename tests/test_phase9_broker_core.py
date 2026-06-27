from datetime import date

import pytest

from app.settings import Settings
from backend.contracts.broker_execution import (
    BrokerCancelRequest,
    BrokerExecutionMode,
    BrokerModifyRequest,
    BrokerOrderIntent,
    BrokerOrderRequest,
    BrokerOrderRole,
    FakeFillRequest,
    LocalOrderStatus,
    TradeExecutionStatus,
)
from backend.contracts.market_data import CanonicalInstrument, FreshnessStatus
from backend.core.enums import TradeSide
from backend.modules.broker_execution.adapters import (
    DryRunBrokerAdapter,
    FakeBrokerAdapter,
)
from backend.modules.broker_execution.state import OrderStateMachine, TradeStateMachine
from backend.modules.broker_execution.validation import (
    BrokerContractValidator,
    IdempotencyKeyGenerator,
    LotSizeValidator,
    OrderPolicyEngine,
    OrderTagGenerator,
    PriceSanityChecker,
    TickRoundingService,
)
from tests.phase9_helpers import phase9_case


def intent(**updates: object) -> BrokerOrderIntent:
    payload: dict[str, object] = {
        "source_decision_id": "DECISION",
        "module3_instruction_id": "INSTRUCTION",
        "trade_id": "TRADE",
        "side": TradeSide.CE,
        "order_role": BrokerOrderRole.ENTRY,
        "intended_action": "Enter",
        "tradingsymbol": "NIFTY26JUN25000CE",
        "instrument_token": 2001,
        "exchange": "NFO",
        "segment": "NFO-OPT",
        "instrument_type": "CE",
        "transaction_type": "BUY",
        "order_type": "LIMIT",
        "quantity": 75,
        "price": 101.05,
        "execution_mode": BrokerExecutionMode.DRY_RUN,
    }
    payload.update(updates)
    return BrokerOrderIntent.model_validate(payload)


def test_broker_service_and_defaults_are_safe() -> None:
    container, _, _, _ = phase9_case()
    status = container.broker_execution_service.get_status()
    assert status.execution_mode is BrokerExecutionMode.DRY_RUN
    assert status.real_order_execution_enabled is False
    assert status.real_order_placement_locked is True
    assert Settings().real_mode_locked is True


def test_dry_run_and_fake_adapter_acknowledgement_are_not_fills() -> None:
    dry = DryRunBrokerAdapter()
    request = BrokerOrderRequest(
        idempotency_key="key",
        intent_id="intent",
        trade_id="trade",
        order_role=BrokerOrderRole.ENTRY,
        tradingsymbol="NIFTY26JUN25000CE",
        transaction_type="BUY",
        order_type="LIMIT",
        quantity=75,
        price=101,
        tag="TPENTRY",
        safety_checklist_id="checklist",
    )
    dry_result = dry.place_order(request)
    fake_result = FakeBrokerAdapter().place_order(
        request.model_copy(update={"execution_mode": BrokerExecutionMode.FAKE_BROKER})
    )
    assert dry_result.broker_order_id is None
    assert dry_result.real_order_sent is False
    assert fake_result.broker_order_id
    assert fake_result.local_order_status is LocalOrderStatus.OPEN
    assert fake_result.filled_quantity == 0


@pytest.mark.parametrize(
    ("updates", "fragment"),
    [
        ({"order_type": "MARKET"}, "MARKET"),
        ({"order_type": "SL-M"}, "SL-M"),
        ({"product": "MIS"}, "NRML"),
        ({"variety": "co"}, "regular"),
        ({"variety": "bo"}, "regular"),
    ],
)
def test_order_policy_blocks_unsafe_shapes(updates: dict[str, object], fragment: str) -> None:
    result = OrderPolicyEngine().evaluate(intent(**updates))
    assert result.blocked is True
    assert any(fragment in reason for reason in result.block_reasons)


def test_contract_lot_tick_price_tag_and_idempotency_validation() -> None:
    selected = CanonicalInstrument(
        instrument_token=2001,
        tradingsymbol="NIFTY26JUN25000CE",
        exchange="NFO",
        segment="NFO-OPT",
        instrument_type="CE",
        expiry=date(2026, 12, 31),
        tick_size=0.05,
        lot_size=75,
    )
    order_intent = intent()
    assert BrokerContractValidator().validate(selected, TradeSide.CE, order_intent) == []
    assert LotSizeValidator.validate(150, selected) == []
    assert LotSizeValidator.validate(100, selected)
    assert TickRoundingService.ceil(101.021, 0.05) == 101.05
    assert TickRoundingService.floor(94.999, 0.05) == 94.95
    assert len(OrderTagGenerator.generate("TRADE", BrokerOrderRole.ENTRY)) <= 20
    assert IdempotencyKeyGenerator.generate(order_intent) == IdempotencyKeyGenerator.generate(
        order_intent
    )


def test_contract_side_missing_expiry_and_price_sanity_blocks() -> None:
    selected = CanonicalInstrument(
        instrument_token=2001,
        tradingsymbol="NIFTY26JUN25000PE",
        exchange="NFO",
        segment="NFO-OPT",
        instrument_type="PE",
        expiry=date(2025, 1, 1),
        tick_size=0.05,
        lot_size=75,
    )
    assert BrokerContractValidator().validate(selected, TradeSide.CE, intent())
    assert BrokerContractValidator().validate(None, TradeSide.CE, intent())
    container, context, _, _ = phase9_case()
    del container
    zero = intent(price=None)
    assert PriceSanityChecker.validate(zero, context.selected_contract, context.selected_tick)
    huge = intent(price=25000)
    assert any(
        "substitution" in reason
        for reason in PriceSanityChecker.validate(
            huge, context.selected_contract, context.selected_tick
        )
    )


def test_order_and_trade_state_machines_enforce_protected_flow() -> None:
    orders = OrderStateMachine()
    assert (
        orders.transition(LocalOrderStatus.OPEN, LocalOrderStatus.PARTIALLY_FILLED)
        is LocalOrderStatus.PARTIALLY_FILLED
    )
    with pytest.raises(ValueError):
        orders.transition(LocalOrderStatus.FILLED, LocalOrderStatus.OPEN)
    trades = TradeStateMachine()
    assert (
        trades.transition(TradeExecutionStatus.ENTRY_FILLED, TradeExecutionStatus.SL_PENDING)
        is TradeExecutionStatus.SL_PENDING
    )
    with pytest.raises(ValueError):
        trades.transition(TradeExecutionStatus.ENTRY_FILLED, TradeExecutionStatus.TRADE_ACTIVE)


def test_entry_partial_fill_protective_sl_modify_and_cancel_guards() -> None:
    container, _, _, request = phase9_case(
        mode=BrokerExecutionMode.FAKE_BROKER, trade_id="TRADE_FLOW"
    )
    service = container.broker_execution_service
    entry = service.execute_workflow(request)
    assert entry.broker_order_id
    assert entry.local_order_status is LocalOrderStatus.OPEN
    filled = service.apply_fake_fill(
        FakeFillRequest(
            broker_order_id=entry.broker_order_id,
            filled_quantity=75,
            average_price=101,
        )
    )
    assert filled.local_status is LocalOrderStatus.PARTIALLY_FILLED
    record = service.list_trades()[0]
    assert record.status is TradeExecutionStatus.ENTRY_PARTIALLY_FILLED
    assert record.protected_quantity == 0
    sl = service.execute_workflow(
        request.model_copy(update={"order_role": BrokerOrderRole.PROTECTIVE_SL})
    )
    assert sl.local_order_status is LocalOrderStatus.TRIGGER_PENDING
    record = service.list_trades()[0]
    assert record.status is TradeExecutionStatus.TRADE_ACTIVE
    assert record.protected_quantity == 75
    blocked_cancel = service.cancel(BrokerCancelRequest(broker_order_id=sl.broker_order_id))
    assert blocked_cancel.accepted_by_adapter is False
    changed = service.modify(
        BrokerModifyRequest(broker_order_id=entry.broker_order_id, price=100.95)
    )
    assert changed.accepted_by_adapter is True


def test_duplicate_active_trade_margin_stale_spread_and_real_gate_block() -> None:
    container, _, _, request = phase9_case()
    service = container.broker_execution_service
    first = service.execute_workflow(request)
    second = service.execute_workflow(request)
    assert first.accepted_by_adapter is True
    assert second.accepted_by_adapter is False

    low_margin, _, _, fake = phase9_case(mode=BrokerExecutionMode.FAKE_BROKER, available_margin=1)
    assert low_margin.broker_execution_service.execute_workflow(fake).accepted_by_adapter is False

    stale_container, _, _, stale = phase9_case()
    stale_tick = stale.selected_tick.model_copy(
        update={"freshness_status": FreshnessStatus.LIVE_STALE_UNEXPECTED}
    )
    assert (
        stale_container.broker_execution_service.execute_workflow(
            stale.model_copy(update={"selected_tick": stale_tick})
        ).accepted_by_adapter
        is False
    )
    spread_container, _, _, spread = phase9_case()
    danger_tick = spread.selected_tick.model_copy(update={"spread_percent": 4})
    assert (
        spread_container.broker_execution_service.execute_workflow(
            spread.model_copy(update={"selected_tick": danger_tick})
        ).accepted_by_adapter
        is False
    )
    real_container, _, _, real = phase9_case(mode=BrokerExecutionMode.REAL_ENABLED)
    assert (
        real_container.broker_execution_service.execute_workflow(real).accepted_by_adapter is False
    )
