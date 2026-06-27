"""Broker adapter protocol and Phase 9 dry-run/fake/real-locked implementations."""

from __future__ import annotations

from typing import Protocol
from uuid import uuid4

from backend.contracts.broker_execution import (
    BrokerCancelRequest,
    BrokerExecutionMode,
    BrokerModifyRequest,
    BrokerOrderRequest,
    BrokerOrderResult,
    BrokerPositionSnapshot,
    BrokerTradeSnapshot,
    CanonicalOrder,
    LocalOrderStatus,
)
from backend.core.masking import redact_sensitive_dict
from backend.core.time_utils import utc_now
from backend.modules.connection.service import ConnectionService


class BrokerAdapter(Protocol):
    def get_adapter_name(self) -> str: ...
    def get_mode(self) -> BrokerExecutionMode: ...
    def validate_connection(self) -> tuple[bool, str]: ...
    def place_order(self, order_request: BrokerOrderRequest) -> BrokerOrderResult: ...
    def modify_order(self, modify_request: BrokerModifyRequest) -> BrokerOrderResult: ...
    def cancel_order(self, cancel_request: BrokerCancelRequest) -> BrokerOrderResult: ...
    def get_orderbook(self) -> list[CanonicalOrder]: ...
    def get_tradebook(self) -> list[BrokerTradeSnapshot]: ...
    def get_positions(self) -> list[BrokerPositionSnapshot]: ...
    def get_margins(self) -> dict[str, float]: ...
    def get_profile(self) -> dict[str, object]: ...
    def is_real_adapter(self) -> bool: ...
    def is_order_action_allowed(self) -> bool: ...


class DryRunBrokerAdapter:
    def get_adapter_name(self) -> str:
        return "DryRunBrokerAdapter"

    def get_mode(self) -> BrokerExecutionMode:
        return BrokerExecutionMode.DRY_RUN

    def validate_connection(self) -> tuple[bool, str]:
        return True, "Dry-run requires no broker connection."

    def place_order(self, order_request: BrokerOrderRequest) -> BrokerOrderResult:
        return BrokerOrderResult(
            request_id=order_request.request_id,
            intent_id=order_request.intent_id,
            trade_id=order_request.trade_id,
            adapter_name=self.get_adapter_name(),
            execution_mode=self.get_mode(),
            action="PLACE",
            accepted_by_adapter=True,
            broker_status="DRY_RUN_PASSED",
            local_order_status=LocalOrderStatus.DRY_RUN_PASSED,
            status_message="Order request passed dry-run; no broker request was sent.",
            pending_quantity=order_request.quantity,
            real_order_sent=False,
            dry_run=True,
        )

    def modify_order(self, modify_request: BrokerModifyRequest) -> BrokerOrderResult:
        return self._dry_result(modify_request.broker_order_id, "MODIFY")

    def cancel_order(self, cancel_request: BrokerCancelRequest) -> BrokerOrderResult:
        return self._dry_result(cancel_request.broker_order_id, "CANCEL")

    def _dry_result(self, local_id: str, action: str) -> BrokerOrderResult:
        return BrokerOrderResult(
            request_id=local_id,
            intent_id=local_id,
            trade_id="DRY_RUN",
            adapter_name=self.get_adapter_name(),
            execution_mode=self.get_mode(),
            action=action,
            accepted_by_adapter=True,
            broker_status="DRY_RUN_PASSED",
            local_order_status=LocalOrderStatus.DRY_RUN_PASSED,
            status_message=f"{action} passed dry-run; no broker request was sent.",
            real_order_sent=False,
            dry_run=True,
        )

    def get_orderbook(self) -> list[CanonicalOrder]:
        return []

    def get_tradebook(self) -> list[BrokerTradeSnapshot]:
        return []

    def get_positions(self) -> list[BrokerPositionSnapshot]:
        return []

    def get_margins(self) -> dict[str, float]:
        return {}

    def get_profile(self) -> dict[str, object]:
        return {"mode": "DRY_RUN"}

    def is_real_adapter(self) -> bool:
        return False

    def is_order_action_allowed(self) -> bool:
        return True


class FakeBrokerAdapter:
    def __init__(self, *, available_margin: float = 1_000_000) -> None:
        self.available_margin = available_margin
        self.orders: dict[str, CanonicalOrder] = {}
        self.trades: list[BrokerTradeSnapshot] = []
        self.positions: dict[str, BrokerPositionSnapshot] = {}
        self.reject_next = False

    def get_adapter_name(self) -> str:
        return "FakeBrokerAdapter"

    def get_mode(self) -> BrokerExecutionMode:
        return BrokerExecutionMode.FAKE_BROKER

    def validate_connection(self) -> tuple[bool, str]:
        return True, "Fake broker is available without network."

    def place_order(self, order_request: BrokerOrderRequest) -> BrokerOrderResult:
        order_id = f"FAKE_{uuid4().hex[:12]}"
        if self.reject_next:
            self.reject_next = False
            order = self._order(order_id, order_request, LocalOrderStatus.REJECTED)
            order = order.model_copy(update={"rejection_reason": "Simulated rejection."})
            self.orders[order_id] = order
            return self._result(order_request, order, accepted=False)
        status = (
            LocalOrderStatus.TRIGGER_PENDING
            if order_request.order_type == "SL"
            else LocalOrderStatus.OPEN
        )
        order = self._order(order_id, order_request, status)
        self.orders[order_id] = order
        return self._result(order_request, order, accepted=True)

    def modify_order(self, modify_request: BrokerModifyRequest) -> BrokerOrderResult:
        order = self.orders.get(modify_request.broker_order_id)
        if order is None or order.local_status not in {
            LocalOrderStatus.OPEN,
            LocalOrderStatus.TRIGGER_PENDING,
            LocalOrderStatus.PARTIALLY_FILLED,
        }:
            return self._mutation_failure(modify_request.broker_order_id, "MODIFY")
        updated = order.model_copy(
            update={
                "price": modify_request.price or order.price,
                "trigger_price": modify_request.trigger_price or order.trigger_price,
                "quantity": modify_request.quantity or order.quantity,
                "modifications_used": order.modifications_used + 1,
                "updated_time": utc_now(),
            }
        )
        self.orders[modify_request.broker_order_id] = updated
        return self._generic_result(updated, "MODIFY", "Modification accepted by fake broker.")

    def cancel_order(self, cancel_request: BrokerCancelRequest) -> BrokerOrderResult:
        order = self.orders.get(cancel_request.broker_order_id)
        if order is None or order.local_status not in {
            LocalOrderStatus.OPEN,
            LocalOrderStatus.TRIGGER_PENDING,
            LocalOrderStatus.PARTIALLY_FILLED,
        }:
            return self._mutation_failure(cancel_request.broker_order_id, "CANCEL")
        updated = order.model_copy(
            update={
                "local_status": LocalOrderStatus.CANCELLED,
                "status": "CANCELLED",
                "cancelled_quantity": order.pending_quantity,
                "pending_quantity": 0,
                "cancelled_time": utc_now(),
                "updated_time": utc_now(),
            }
        )
        self.orders[cancel_request.broker_order_id] = updated
        return self._generic_result(updated, "CANCEL", "Cancellation accepted by fake broker.")

    def simulate_fill(
        self, broker_order_id: str, filled_quantity: int, average_price: float
    ) -> CanonicalOrder:
        order = self.orders[broker_order_id]
        total_filled = min(order.quantity, order.filled_quantity + filled_quantity)
        pending = order.quantity - total_filled
        status = LocalOrderStatus.FILLED if pending == 0 else LocalOrderStatus.PARTIALLY_FILLED
        updated = order.model_copy(
            update={
                "filled_quantity": total_filled,
                "pending_quantity": pending,
                "average_price": average_price,
                "local_status": status,
                "status": "COMPLETE" if pending == 0 else "OPEN",
                "filled_time": utc_now() if pending == 0 else None,
                "updated_time": utc_now(),
            }
        )
        self.orders[broker_order_id] = updated
        trade = BrokerTradeSnapshot(
            trade_id=f"FTR_{uuid4().hex[:10]}",
            order_id=broker_order_id,
            tradingsymbol=order.tradingsymbol,
            instrument_token=order.instrument_token,
            transaction_type=order.transaction_type,
            average_price=average_price,
            quantity=filled_quantity,
        )
        self.trades.append(trade)
        signed = filled_quantity if order.transaction_type == "BUY" else -filled_quantity
        current = self.positions.get(order.tradingsymbol)
        quantity = (current.quantity if current else 0) + signed
        self.positions[order.tradingsymbol] = BrokerPositionSnapshot(
            tradingsymbol=order.tradingsymbol,
            instrument_token=order.instrument_token,
            quantity=quantity,
            average_price=average_price,
            last_price=average_price,
            buy_quantity=(current.buy_quantity if current else 0)
            + (filled_quantity if signed > 0 else 0),
            sell_quantity=(current.sell_quantity if current else 0)
            + (filled_quantity if signed < 0 else 0),
        )
        return updated

    def simulate_manual_cancel(self, broker_order_id: str) -> None:
        order = self.orders[broker_order_id]
        self.orders[broker_order_id] = order.model_copy(
            update={
                "local_status": LocalOrderStatus.CANCELLED,
                "status": "CANCELLED",
                "pending_quantity": 0,
                "cancelled_quantity": order.pending_quantity,
                "updated_time": utc_now(),
            }
        )

    def get_orderbook(self) -> list[CanonicalOrder]:
        return list(self.orders.values())

    def get_tradebook(self) -> list[BrokerTradeSnapshot]:
        return list(self.trades)

    def get_positions(self) -> list[BrokerPositionSnapshot]:
        return list(self.positions.values())

    def get_margins(self) -> dict[str, float]:
        return {"available": self.available_margin}

    def get_profile(self) -> dict[str, object]:
        return {"user_id": "FAKE", "broker": "FAKE_BROKER"}

    def is_real_adapter(self) -> bool:
        return False

    def is_order_action_allowed(self) -> bool:
        return True

    @staticmethod
    def _order(
        order_id: str,
        request: BrokerOrderRequest,
        status: LocalOrderStatus,
    ) -> CanonicalOrder:
        return CanonicalOrder(
            order_id=order_id,
            broker_order_id=order_id,
            request_id=request.request_id,
            idempotency_key=request.idempotency_key,
            trade_id=request.trade_id,
            order_role=request.order_role.value,
            tradingsymbol=request.tradingsymbol,
            exchange=request.exchange,
            transaction_type=request.transaction_type,
            order_type=request.order_type,
            product=request.product,
            variety=request.variety,
            quantity=request.quantity,
            price=request.price,
            trigger_price=request.trigger_price,
            status="REJECTED" if status is LocalOrderStatus.REJECTED else status.value,
            local_status=status,
            pending_quantity=request.quantity if status is not LocalOrderStatus.REJECTED else 0,
            rejection_reason="Simulated rejection."
            if status is LocalOrderStatus.REJECTED
            else None,
            tag=request.tag,
            created_time=utc_now(),
            updated_time=utc_now(),
            source_mode="FAKE_BROKER",
        )

    def _result(
        self,
        request: BrokerOrderRequest,
        order: CanonicalOrder,
        *,
        accepted: bool,
    ) -> BrokerOrderResult:
        return BrokerOrderResult(
            request_id=request.request_id,
            intent_id=request.intent_id,
            trade_id=request.trade_id,
            adapter_name=self.get_adapter_name(),
            execution_mode=self.get_mode(),
            action="PLACE",
            accepted_by_adapter=accepted,
            broker_order_id=order.broker_order_id,
            broker_status=order.status,
            local_order_status=order.local_status,
            status_message=(
                "Fake broker acknowledged order; this is not a fill."
                if accepted
                else "Fake broker rejected order."
            ),
            rejection_reason=order.rejection_reason,
            rejection_category="SIMULATED" if not accepted else None,
            filled_quantity=order.filled_quantity,
            pending_quantity=order.pending_quantity,
            raw_response_redacted=redact_sensitive_dict(
                {
                    "order_id": order.broker_order_id,
                    "status": order.status,
                }
            ),
            real_order_sent=False,
            dry_run=False,
            fake_order=True,
        )

    def _generic_result(
        self, order: CanonicalOrder, action: str, message: str
    ) -> BrokerOrderResult:
        return BrokerOrderResult(
            request_id=order.request_id or order.order_id or "UNKNOWN",
            intent_id=order.idempotency_key or order.order_id or "UNKNOWN",
            trade_id=order.trade_id,
            adapter_name=self.get_adapter_name(),
            execution_mode=self.get_mode(),
            action=action,
            accepted_by_adapter=True,
            broker_order_id=order.broker_order_id,
            broker_status=order.status,
            local_order_status=order.local_status,
            status_message=message,
            filled_quantity=order.filled_quantity,
            pending_quantity=order.pending_quantity,
            real_order_sent=False,
            dry_run=False,
            fake_order=True,
        )

    def _mutation_failure(self, broker_order_id: str, action: str) -> BrokerOrderResult:
        return BrokerOrderResult(
            request_id=broker_order_id,
            intent_id=broker_order_id,
            trade_id="UNKNOWN",
            adapter_name=self.get_adapter_name(),
            execution_mode=self.get_mode(),
            action=action,
            status_message="Order is missing or not in a mutable broker state.",
            rejection_reason="UNKNOWN_OR_TERMINAL_ORDER_STATE",
            rejection_category="STATE",
            local_order_status=LocalOrderStatus.REJECTED,
            fake_order=True,
            dry_run=False,
        )


class RealZerodhaBrokerAdapter:
    """Real adapter boundary. All order writes remain locked throughout Phase 9."""

    def __init__(self, connection: ConnectionService) -> None:
        self.connection = connection

    def get_adapter_name(self) -> str:
        return "RealZerodhaBrokerAdapter[LOCKED]"

    def get_mode(self) -> BrokerExecutionMode:
        return BrokerExecutionMode.REAL_LOCKED

    def validate_connection(self) -> tuple[bool, str]:
        valid = self.connection.manager.session_valid
        return valid, (
            "Zerodha session is valid, but real order actions remain locked."
            if valid
            else "Valid Zerodha session is unavailable."
        )

    def place_order(self, order_request: BrokerOrderRequest) -> BrokerOrderResult:
        return self._locked(
            order_request.request_id,
            order_request.intent_id,
            order_request.trade_id,
            "PLACE",
        )

    def modify_order(self, modify_request: BrokerModifyRequest) -> BrokerOrderResult:
        return self._locked(
            modify_request.broker_order_id,
            modify_request.broker_order_id,
            "UNKNOWN",
            "MODIFY",
        )

    def cancel_order(self, cancel_request: BrokerCancelRequest) -> BrokerOrderResult:
        return self._locked(
            cancel_request.broker_order_id,
            cancel_request.broker_order_id,
            "UNKNOWN",
            "CANCEL",
        )

    def get_orderbook(self) -> list[CanonicalOrder]:
        return []

    def get_tradebook(self) -> list[BrokerTradeSnapshot]:
        return []

    def get_positions(self) -> list[BrokerPositionSnapshot]:
        return []

    def get_margins(self) -> dict[str, float]:
        return {}

    def get_profile(self) -> dict[str, object]:
        status = self.connection.get_connection_status()
        return {
            "session_valid": status.session_valid,
            "user_id": status.profile.user_id if status.profile else None,
        }

    def is_real_adapter(self) -> bool:
        return True

    def is_order_action_allowed(self) -> bool:
        return False

    def _locked(
        self, request_id: str, intent_id: str, trade_id: str, action: str
    ) -> BrokerOrderResult:
        return BrokerOrderResult(
            request_id=request_id,
            intent_id=intent_id,
            trade_id=trade_id,
            adapter_name=self.get_adapter_name(),
            execution_mode=BrokerExecutionMode.REAL_LOCKED,
            action=action,
            accepted_by_adapter=False,
            broker_status="REAL_TRADING_LOCKED_PHASE_9",
            local_order_status=LocalOrderStatus.REAL_LOCKED,
            status_message="REAL_TRADING_LOCKED_PHASE_9",
            rejection_reason="Real broker writes are disabled in Phase 9.",
            rejection_category="PHASE_SAFETY_LOCK",
            real_order_sent=False,
            dry_run=False,
            fake_order=False,
        )
