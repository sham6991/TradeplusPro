from app.settings import Settings
from backend.contracts.broker_execution import (
    BrokerExecutionMode,
    BrokerOrderRole,
    BrokerWorkflowRequest,
)
from backend.core.service_container import ServiceContainer
from tests.phase8_helpers import context


def phase9_case(
    *,
    mode: BrokerExecutionMode = BrokerExecutionMode.DRY_RUN,
    role: BrokerOrderRole = BrokerOrderRole.ENTRY,
    trade_id: str | None = None,
    quantity: int | None = None,
    available_margin: float | None = None,
):
    container = ServiceContainer(Settings(environment="test"))
    strategy_context = context()
    decision = container.trade_strategy_service.evaluate_from_context(strategy_context)
    request = BrokerWorkflowRequest(
        strategy_decision=decision,
        selected_contract=strategy_context.selected_contract,
        selected_tick=strategy_context.selected_tick,
        execution_mode=mode,
        order_role=role,
        trade_id=trade_id,
        quantity=quantity,
        available_margin=available_margin,
    )
    return container, strategy_context, decision, request
