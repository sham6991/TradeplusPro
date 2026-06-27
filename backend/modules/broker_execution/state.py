"""Execution event storage, order/trade state machines, and protection tracking."""

from __future__ import annotations

from backend.contracts.broker_execution import (
    CanonicalOrder,
    ExecutionEvent,
    LocalOrderStatus,
    TradeExecutionRecord,
    TradeExecutionStatus,
)
from backend.core.enums import TradeSide
from backend.core.masking import redact_sensitive_dict
from backend.core.time_utils import utc_now


class ExecutionEventStore:
    def __init__(self) -> None:
        self.events: list[ExecutionEvent] = []

    def record(
        self,
        event_type: str,
        message: str,
        *,
        trade_id: str | None = None,
        order_id: str | None = None,
        severity: str = "INFO",
        details: dict[str, object] | None = None,
    ) -> ExecutionEvent:
        event = ExecutionEvent(
            event_type=event_type,
            message=message,
            trade_id=trade_id,
            order_id=order_id,
            severity=severity,
            details=redact_sensitive_dict(details or {}),
        )
        self.events.append(event)
        return event

    def list(self) -> list[ExecutionEvent]:
        return list(self.events)


class OrderStateMachine:
    ALLOWED: dict[LocalOrderStatus, set[LocalOrderStatus]] = {
        LocalOrderStatus.INTENT_CREATED: {
            LocalOrderStatus.VALIDATION_PENDING,
            LocalOrderStatus.REJECTED,
        },
        LocalOrderStatus.VALIDATION_PENDING: {
            LocalOrderStatus.VALIDATED,
            LocalOrderStatus.DRY_RUN_FAILED,
            LocalOrderStatus.REJECTED,
        },
        LocalOrderStatus.VALIDATED: {
            LocalOrderStatus.DRY_RUN_PASSED,
            LocalOrderStatus.ADAPTER_ACCEPTED,
            LocalOrderStatus.REAL_LOCKED,
            LocalOrderStatus.REJECTED,
        },
        LocalOrderStatus.ADAPTER_ACCEPTED: {
            LocalOrderStatus.OPEN,
            LocalOrderStatus.TRIGGER_PENDING,
            LocalOrderStatus.REJECTED,
        },
        LocalOrderStatus.OPEN: {
            LocalOrderStatus.PARTIALLY_FILLED,
            LocalOrderStatus.FILLED,
            LocalOrderStatus.MODIFY_PENDING,
            LocalOrderStatus.CANCEL_PENDING,
            LocalOrderStatus.CANCELLED,
            LocalOrderStatus.REJECTED,
        },
        LocalOrderStatus.TRIGGER_PENDING: {
            LocalOrderStatus.OPEN,
            LocalOrderStatus.FILLED,
            LocalOrderStatus.MODIFY_PENDING,
            LocalOrderStatus.CANCEL_PENDING,
            LocalOrderStatus.CANCELLED,
            LocalOrderStatus.REJECTED,
        },
        LocalOrderStatus.PARTIALLY_FILLED: {
            LocalOrderStatus.PARTIALLY_FILLED,
            LocalOrderStatus.FILLED,
            LocalOrderStatus.MODIFY_PENDING,
            LocalOrderStatus.CANCEL_PENDING,
            LocalOrderStatus.CANCELLED,
        },
        LocalOrderStatus.MODIFY_PENDING: {
            LocalOrderStatus.OPEN,
            LocalOrderStatus.TRIGGER_PENDING,
            LocalOrderStatus.REJECTED,
        },
        LocalOrderStatus.CANCEL_PENDING: {
            LocalOrderStatus.CANCELLED,
            LocalOrderStatus.FILLED,
            LocalOrderStatus.REJECTED,
        },
    }

    def transition(self, current: LocalOrderStatus, target: LocalOrderStatus) -> LocalOrderStatus:
        if target not in self.ALLOWED.get(current, set()):
            raise ValueError(
                f"Forbidden broker order transition: {current.value} -> {target.value}"
            )
        return target


class TradeStateMachine:
    ALLOWED: dict[TradeExecutionStatus, set[TradeExecutionStatus]] = {
        TradeExecutionStatus.IDLE: {
            TradeExecutionStatus.ENTRY_PENDING,
            TradeExecutionStatus.ERROR_LOCKED,
        },
        TradeExecutionStatus.ENTRY_PENDING: {
            TradeExecutionStatus.ENTRY_PARTIALLY_FILLED,
            TradeExecutionStatus.ENTRY_FILLED,
            TradeExecutionStatus.IDLE,
            TradeExecutionStatus.ERROR_LOCKED,
        },
        TradeExecutionStatus.ENTRY_PARTIALLY_FILLED: {
            TradeExecutionStatus.ENTRY_PARTIALLY_FILLED,
            TradeExecutionStatus.ENTRY_FILLED,
            TradeExecutionStatus.SL_PENDING,
            TradeExecutionStatus.PROTECTION_FAILED,
        },
        TradeExecutionStatus.ENTRY_FILLED: {
            TradeExecutionStatus.SL_PENDING,
            TradeExecutionStatus.PROTECTION_FAILED,
        },
        TradeExecutionStatus.SL_PENDING: {
            TradeExecutionStatus.TRADE_PROTECTED,
            TradeExecutionStatus.PROTECTION_FAILED,
        },
        TradeExecutionStatus.TRADE_PROTECTED: {
            TradeExecutionStatus.TRADE_ACTIVE,
            TradeExecutionStatus.EXIT_PENDING,
            TradeExecutionStatus.RECONCILIATION_REQUIRED,
        },
        TradeExecutionStatus.TRADE_ACTIVE: {
            TradeExecutionStatus.EXIT_PENDING,
            TradeExecutionStatus.RECONCILIATION_REQUIRED,
            TradeExecutionStatus.ERROR_LOCKED,
        },
        TradeExecutionStatus.EXIT_PENDING: {
            TradeExecutionStatus.TRADE_CLOSED,
            TradeExecutionStatus.RECONCILIATION_REQUIRED,
        },
        TradeExecutionStatus.PROTECTION_FAILED: {
            TradeExecutionStatus.RECONCILIATION_REQUIRED,
            TradeExecutionStatus.ERROR_LOCKED,
        },
        TradeExecutionStatus.RECONCILIATION_REQUIRED: {
            TradeExecutionStatus.TRADE_PROTECTED,
            TradeExecutionStatus.TRADE_ACTIVE,
            TradeExecutionStatus.TRADE_CLOSED,
            TradeExecutionStatus.ERROR_LOCKED,
        },
    }

    def transition(
        self, current: TradeExecutionStatus, target: TradeExecutionStatus
    ) -> TradeExecutionStatus:
        if target not in self.ALLOWED.get(current, set()):
            raise ValueError(f"Forbidden trade transition: {current.value} -> {target.value}")
        return target


class TradeProtectionTracker:
    def __init__(self) -> None:
        self.records: dict[str, TradeExecutionRecord] = {}
        self.machine = TradeStateMachine()

    def start_entry(
        self,
        trade_id: str,
        side: TradeSide,
        symbol: str,
        quantity: int,
        order_id: str | None,
    ) -> TradeExecutionRecord:
        record = TradeExecutionRecord(
            trade_id=trade_id,
            status=TradeExecutionStatus.ENTRY_PENDING,
            side=side,
            tradingsymbol=symbol,
            intended_quantity=quantity,
            entry_order_id=order_id,
            reason_summary=["Entry acknowledged; fill is not assumed."],
        )
        self.records[trade_id] = record
        return record

    def apply_fill(self, order: CanonicalOrder) -> TradeExecutionRecord:
        record = self.records[order.trade_id]
        status: TradeExecutionStatus = (
            TradeExecutionStatus.ENTRY_FILLED
            if order.pending_quantity == 0
            else TradeExecutionStatus.ENTRY_PARTIALLY_FILLED
        )
        current = record.status
        next_status: TradeExecutionStatus
        if current is TradeExecutionStatus.ENTRY_PARTIALLY_FILLED and status is current:
            next_status = current
        else:
            next_status = self.machine.transition(current, status)
        updated = record.model_copy(
            update={
                "status": next_status,
                "filled_quantity": order.filled_quantity,
                "reason_summary": [
                    f"Broker-confirmed filled quantity is {order.filled_quantity}.",
                    "Protective SL is required before trade activation.",
                ],
                "updated_at": utc_now(),
            }
        )
        self.records[order.trade_id] = updated
        return updated

    def mark_sl_pending(self, trade_id: str) -> TradeExecutionRecord:
        record = self.records[trade_id]
        updated = record.model_copy(
            update={
                "status": self.machine.transition(record.status, TradeExecutionStatus.SL_PENDING),
                "updated_at": utc_now(),
            }
        )
        self.records[trade_id] = updated
        return updated

    def confirm_protection(
        self, trade_id: str, sl_order_id: str, protected_quantity: int
    ) -> TradeExecutionRecord:
        record = self.records[trade_id]
        protected = self.machine.transition(record.status, TradeExecutionStatus.TRADE_PROTECTED)
        active = self.machine.transition(protected, TradeExecutionStatus.TRADE_ACTIVE)
        updated = record.model_copy(
            update={
                "status": active,
                "protective_sl_order_id": sl_order_id,
                "protected_quantity": protected_quantity,
                "reason_summary": ["Broker-confirmed filled quantity is protected."],
                "updated_at": utc_now(),
            }
        )
        self.records[trade_id] = updated
        return updated

    def protection_failed(self, trade_id: str, reason: str) -> TradeExecutionRecord:
        record = self.records[trade_id]
        updated = record.model_copy(
            update={
                "status": self.machine.transition(
                    record.status, TradeExecutionStatus.PROTECTION_FAILED
                ),
                "reason_summary": [reason],
                "reconciliation_required": True,
                "updated_at": utc_now(),
            }
        )
        self.records[trade_id] = updated
        return updated

    def active_records(self) -> list[TradeExecutionRecord]:
        return [
            record
            for record in self.records.values()
            if record.status not in {TradeExecutionStatus.IDLE, TradeExecutionStatus.TRADE_CLOSED}
        ]
