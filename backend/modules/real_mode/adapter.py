"""Mocked controlled real adapter for Phase 12 tests and dry safety wiring."""

from __future__ import annotations

from uuid import uuid4

from backend.contracts.broker_execution import (
    BrokerCancelRequest,
    BrokerExecutionMode,
    BrokerModifyRequest,
    BrokerOrderRequest,
    BrokerOrderResult,
    LocalOrderStatus,
)
from backend.core.masking import redact_sensitive_dict


class MockControlledRealBrokerAdapter:
    """A real-adapter shaped boundary that never calls Zerodha in tests."""

    def get_adapter_name(self) -> str:
        return "MockControlledRealBrokerAdapter[PHASE_12]"

    def place_order(self, request: BrokerOrderRequest) -> BrokerOrderResult:
        order_id = f"MOCK_REAL_{uuid4().hex[:12]}"
        status = (
            LocalOrderStatus.TRIGGER_PENDING
            if request.order_type == "SL"
            else LocalOrderStatus.OPEN
        )
        return BrokerOrderResult(
            request_id=request.request_id,
            intent_id=request.intent_id,
            trade_id=request.trade_id,
            adapter_name=self.get_adapter_name(),
            execution_mode=BrokerExecutionMode.REAL_ENABLED,
            action="PLACE",
            accepted_by_adapter=True,
            broker_order_id=order_id,
            broker_status="ACKNOWLEDGED_NOT_FILLED",
            local_order_status=status,
            status_message="Mocked real adapter acknowledged order; this is not a fill.",
            pending_quantity=request.quantity,
            raw_response_redacted=redact_sensitive_dict({"order_id": order_id}),
            real_order_sent=True,
            dry_run=False,
            fake_order=False,
            warnings=["Mocked adapter only; no Zerodha network order was sent by tests."],
        )

    def modify_order(self, request: BrokerModifyRequest) -> BrokerOrderResult:
        return BrokerOrderResult(
            request_id=request.broker_order_id,
            intent_id=request.broker_order_id,
            trade_id="REAL_MODIFY",
            adapter_name=self.get_adapter_name(),
            execution_mode=BrokerExecutionMode.REAL_ENABLED,
            action="MODIFY",
            accepted_by_adapter=True,
            broker_order_id=request.broker_order_id,
            broker_status="MODIFY_ACKNOWLEDGED",
            local_order_status=LocalOrderStatus.OPEN,
            status_message="Mocked real adapter acknowledged modification.",
            real_order_sent=True,
            dry_run=False,
            fake_order=False,
        )

    def cancel_order(self, request: BrokerCancelRequest) -> BrokerOrderResult:
        return BrokerOrderResult(
            request_id=request.broker_order_id,
            intent_id=request.broker_order_id,
            trade_id="REAL_CANCEL",
            adapter_name=self.get_adapter_name(),
            execution_mode=BrokerExecutionMode.REAL_ENABLED,
            action="CANCEL",
            accepted_by_adapter=True,
            broker_order_id=request.broker_order_id,
            broker_status="CANCEL_ACKNOWLEDGED",
            local_order_status=LocalOrderStatus.CANCELLED,
            status_message="Mocked real adapter acknowledged cancellation.",
            real_order_sent=True,
            dry_run=False,
            fake_order=False,
        )
