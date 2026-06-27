"""Reconciliation, manual-intervention detection, recovery, and kill switch."""

from __future__ import annotations

from backend.contracts.broker_execution import (
    BrokerSnapshotBundle,
    CanonicalOrder,
    CrashRecoveryReport,
    KillSwitchState,
    KillSwitchStatus,
    LocalOrderStatus,
    ReconciliationReport,
    ReconciliationStatus,
    RecoveryStatus,
    TradeExecutionRecord,
    TradeExecutionStatus,
)
from backend.core.time_utils import utc_now


class ManualInterventionDetector:
    @staticmethod
    def detect(
        local_orders: list[CanonicalOrder],
        broker_snapshot: BrokerSnapshotBundle,
    ) -> list[str]:
        reasons: list[str] = []
        local_by_id = {
            order.broker_order_id: order for order in local_orders if order.broker_order_id
        }
        for broker in broker_snapshot.orders:
            broker_order_id = broker.broker_order_id
            if broker_order_id is None:
                reasons.append("Broker snapshot contains an order without order_id.")
                continue
            local = local_by_id.get(broker_order_id)
            if local is None:
                reasons.append(f"Unknown broker order detected: {broker_order_id}.")
                continue
            if broker.local_status is LocalOrderStatus.CANCELLED and local.local_status not in {
                LocalOrderStatus.CANCELLED,
                LocalOrderStatus.CANCEL_PENDING,
            }:
                reasons.append(f"Broker-side cancellation detected for {broker_order_id}.")
            if broker.quantity != local.quantity or broker.price != local.price:
                reasons.append(f"Broker-side order change detected for {broker_order_id}.")
        return reasons


class ReconciliationEngine:
    def reconcile(
        self,
        local_orders: list[CanonicalOrder],
        trades: list[TradeExecutionRecord],
        broker_snapshot: BrokerSnapshotBundle,
    ) -> ReconciliationReport:
        local_ids = {order.broker_order_id for order in local_orders if order.broker_order_id}
        broker_ids = {
            order.broker_order_id for order in broker_snapshot.orders if order.broker_order_id
        }
        missing = sorted(local_ids - broker_ids)
        unknown = sorted(broker_ids - local_ids)
        matching = sorted(local_ids & broker_ids)
        position_by_symbol = {
            position.tradingsymbol: position.quantity for position in broker_snapshot.positions
        }
        position_mismatches: list[str] = []
        missing_sl: list[str] = []
        for trade in trades:
            expected = trade.filled_quantity - trade.exited_quantity
            actual = position_by_symbol.get(trade.tradingsymbol or "", 0)
            if expected != actual:
                position_mismatches.append(f"{trade.trade_id}: local {expected}, broker {actual}.")
            if trade.filled_quantity > 0 and trade.protected_quantity < trade.filled_quantity:
                missing_sl.append(trade.trade_id)
        interventions = ManualInterventionDetector.detect(local_orders, broker_snapshot)
        reasons = [
            *(f"Missing broker order: {item}." for item in missing),
            *(f"Unknown broker order: {item}." for item in unknown),
            *position_mismatches,
            *(f"Missing protection: {item}." for item in missing_sl),
            *interventions,
        ]
        if interventions:
            status = ReconciliationStatus.MANUAL_INTERVENTION
        elif reasons:
            status = ReconciliationStatus.MISMATCH
        else:
            status = ReconciliationStatus.MATCHED
        return ReconciliationReport(
            status=status,
            matching_order_ids=matching,
            missing_local_order_ids=missing,
            unknown_broker_order_ids=unknown,
            position_mismatches=position_mismatches,
            missing_protective_sl_trade_ids=missing_sl,
            manual_intervention_detected=bool(interventions),
            blocks_new_entries=bool(reasons),
            reasons=reasons or ["Local and broker snapshots match."],
        )


class CrashRecoveryEngine:
    @staticmethod
    def run(
        local_orders: list[CanonicalOrder],
        trades: list[TradeExecutionRecord],
    ) -> CrashRecoveryReport:
        pending = [
            order.broker_order_id or order.order_id or "UNKNOWN"
            for order in local_orders
            if order.local_status
            in {
                LocalOrderStatus.OPEN,
                LocalOrderStatus.TRIGGER_PENDING,
                LocalOrderStatus.PARTIALLY_FILLED,
                LocalOrderStatus.MODIFY_PENDING,
                LocalOrderStatus.CANCEL_PENDING,
            }
        ]
        active = [
            trade.trade_id
            for trade in trades
            if trade.status not in {TradeExecutionStatus.IDLE, TradeExecutionStatus.TRADE_CLOSED}
        ]
        unprotected = [
            trade.trade_id for trade in trades if trade.filled_quantity > trade.protected_quantity
        ]
        if unprotected:
            status = RecoveryStatus.ACTIVE_UNPROTECTED
        elif pending:
            status = RecoveryStatus.PENDING_ORDER_FOUND
        elif active:
            status = RecoveryStatus.ACTIVE_PROTECTED
        else:
            status = RecoveryStatus.CLEAN
        actions: list[str] = []
        if pending:
            actions.append("Reconcile pending orders before new entries.")
        if unprotected:
            actions.append("Immediate user review is required for unprotected filled quantity.")
        return CrashRecoveryReport(
            status=status,
            pending_order_ids=pending,
            active_trade_ids=active,
            unprotected_trade_ids=unprotected,
            emergency_action_required=bool(unprotected),
            blocks_new_entries=bool(pending or active or unprotected),
            required_user_actions=actions,
        )


class KillSwitch:
    def __init__(self) -> None:
        self.state = KillSwitchState()

    def trigger(self, reason: str) -> KillSwitchState:
        self.state = KillSwitchState(
            status=KillSwitchStatus.TRIGGERED,
            triggered=True,
            reason=reason,
            triggered_at=utc_now(),
            blocks_new_orders=True,
        )
        return self.state

    def reset(self, *, safe_state: bool) -> KillSwitchState:
        if not safe_state:
            raise ValueError(
                "Kill switch cannot reset while orders/trades/reconciliation are unresolved."
            )
        self.state = KillSwitchState(reset_at=utc_now())
        return self.state
