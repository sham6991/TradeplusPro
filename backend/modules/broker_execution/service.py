"""Phase 9 dry-run-first broker execution facade."""

from __future__ import annotations

from uuid import uuid4

from app.settings import Settings
from backend.contracts.broker_execution import (
    BrokerCancelRequest,
    BrokerExecutionMode,
    BrokerExecutionState,
    BrokerExecutionStatus,
    BrokerModifyRequest,
    BrokerOrderRequest,
    BrokerOrderResult,
    BrokerOrderRole,
    BrokerSnapshotBundle,
    BrokerWorkflowRequest,
    CanonicalOrder,
    CrashRecoveryReport,
    ExecutionEvent,
    FakeFillRequest,
    KillSwitchState,
    LocalOrderStatus,
    PreOrderSafetyChecklist,
    ReconciliationReport,
    TradeExecutionRecord,
)
from backend.contracts.trade_strategy import (
    InitialSLPlan,
    InstructionType,
    Module3Instruction,
    TradeStrategyDecision,
)
from backend.core.audit import AuditService
from backend.core.responses import ApiResponse
from backend.modules.broker_execution.adapters import (
    BrokerAdapter,
    DryRunBrokerAdapter,
    FakeBrokerAdapter,
    RealZerodhaBrokerAdapter,
)
from backend.modules.broker_execution.recovery import (
    CrashRecoveryEngine,
    KillSwitch,
    ReconciliationEngine,
)
from backend.modules.broker_execution.state import (
    ExecutionEventStore,
    TradeProtectionTracker,
)
from backend.modules.broker_execution.validation import (
    BrokerOrderBuilder,
    DuplicateOrderGuard,
    IdempotencyKeyGenerator,
    PreOrderChecklistEngine,
)
from backend.modules.connection.service import ConnectionService
from backend.modules.market_data.service import MarketDataService
from backend.modules.trade_strategy.service import TradeStrategyService


class BrokerExecutionService:
    def __init__(
        self,
        settings: Settings,
        trade_strategy_service: TradeStrategyService,
        market_data_service: MarketDataService,
        connection_service: ConnectionService,
        audit_service: AuditService,
    ) -> None:
        self.settings = settings
        self.trade_strategy = trade_strategy_service
        self.market_data = market_data_service
        self.connection = connection_service
        self.audit = audit_service
        self.dry_run_adapter = DryRunBrokerAdapter()
        self.fake_adapter = FakeBrokerAdapter()
        self.real_adapter = RealZerodhaBrokerAdapter(connection_service)
        self.builder = BrokerOrderBuilder()
        self.checklists = PreOrderChecklistEngine(settings)
        self.duplicates = DuplicateOrderGuard()
        self.events = ExecutionEventStore()
        self.protection = TradeProtectionTracker()
        self.reconciliation = ReconciliationEngine()
        self.kill_switch = KillSwitch()
        self.local_orders: dict[str, CanonicalOrder] = {}
        self.results: list[BrokerOrderResult] = []
        self.latest_checklist: PreOrderSafetyChecklist | None = None
        self.latest_reconciliation = ReconciliationReport()
        self.latest_recovery = CrashRecoveryReport()

    def get_status(self) -> BrokerExecutionStatus:
        pending = sum(
            order.local_status
            in {
                LocalOrderStatus.OPEN,
                LocalOrderStatus.TRIGGER_PENDING,
                LocalOrderStatus.PARTIALLY_FILLED,
                LocalOrderStatus.MODIFY_PENDING,
                LocalOrderStatus.CANCEL_PENDING,
            }
            for order in self.local_orders.values()
        )
        return BrokerExecutionStatus(
            execution_mode=BrokerExecutionMode.DRY_RUN,
            adapter_name=self.dry_run_adapter.get_adapter_name(),
            local_order_count=len(self.local_orders),
            event_count=len(self.events.events),
            active_trade_count=len(self.protection.active_records()),
            pending_order_count=pending,
            kill_switch_triggered=self.kill_switch.state.triggered,
            warnings=[
                "Order ID/adapter acknowledgement is never treated as a fill.",
                "Real Zerodha place/modify/cancel actions return REAL_TRADING_LOCKED_PHASE_9.",
                "Protective SL is mandatory for broker-confirmed filled quantity.",
            ],
        )

    def get_execution_state(self) -> BrokerExecutionState:
        active = self.protection.active_records()
        pending = any(
            order.local_status
            in {
                LocalOrderStatus.OPEN,
                LocalOrderStatus.TRIGGER_PENDING,
                LocalOrderStatus.PARTIALLY_FILLED,
                LocalOrderStatus.MODIFY_PENDING,
                LocalOrderStatus.CANCEL_PENDING,
            }
            for order in self.local_orders.values()
        )
        protected = any(
            record.protected_quantity >= record.filled_quantity > 0 for record in active
        )
        latest = self.results[-1] if self.results else None
        return BrokerExecutionState(
            active_trade_exists=bool(active),
            pending_order_exists=pending,
            protective_sl_exists=protected,
            last_order_status=(latest.local_order_status.value if latest else None),
            modification_count=max(
                (order.modifications_used for order in self.local_orders.values()),
                default=0,
            ),
            kill_switch=self.kill_switch.state,
            reconciliation_status=self.latest_reconciliation.status,
        )

    def get_mode(self) -> dict[str, object]:
        return {
            "execution_mode": BrokerExecutionMode.DRY_RUN.value,
            "real_order_execution_enabled": False,
            "real_order_placement_locked": True,
            "fake_broker_available": True,
            "paper_bridge_available": False,
        }

    def execute_workflow(self, request: BrokerWorkflowRequest) -> BrokerOrderResult:
        decision = request.strategy_decision or self.trade_strategy.get_latest_decision()
        role = request.order_role
        instruction = request.instruction or self._instruction(decision, role)
        if instruction.instruction_type is InstructionType.NO_ACTION:
            return self._blocked_result(
                request,
                "MODULE_2_INSTRUCTION_REQUIRED",
                "No actionable Module 2 instruction is available.",
            )
        instrument = request.selected_contract or decision.selected_contract
        if instrument is None:
            return self._blocked_result(
                request,
                "CONTRACT_REQUIRED",
                "Explicit user-selected contract is required.",
            )
        master = self.connection.manager.lookup_instrument_by_symbol(instrument.tradingsymbol)
        if master is not None:
            instrument = master
        tick = request.selected_tick
        if tick is None and instrument.instrument_token is not None:
            tick = self.market_data.manager.latest_ticks.get_latest_tick(
                instrument.instrument_token
            )
        trade_id = request.trade_id or f"TRADE_{decision.decision_id}"
        quantity = request.quantity
        if role is BrokerOrderRole.PROTECTIVE_SL and quantity is None:
            record = self.protection.records.get(trade_id)
            quantity = record.filled_quantity if record else None
        intent = self.builder.build_intent(
            decision,
            instruction,
            instrument,
            role,
            request.execution_mode,
            trade_id=trade_id,
            quantity=quantity,
            price=request.price,
            trigger_price=request.trigger_price,
        )
        key = IdempotencyKeyGenerator.generate(intent)
        active_conflict = bool(self.protection.active_records())
        adapter = self._adapter(request.execution_mode)
        available_margin = (
            request.available_margin
            if request.available_margin is not None
            else (
                adapter.get_margins().get("available")
                if request.execution_mode is BrokerExecutionMode.FAKE_BROKER
                else None
            )
        )
        checklist, margin = self.checklists.evaluate(
            intent,
            decision,
            instrument,
            tick,
            duplicate=self.duplicates.is_duplicate(key),
            active_trade_conflict=active_conflict,
            kill_switch_triggered=self.kill_switch.state.triggered,
            available_margin=available_margin,
            connection_session_valid=self.connection.manager.session_valid,
        )
        self.latest_checklist = checklist
        self.events.record(
            "PRE_ORDER_CHECKLIST",
            "Pre-order safety checklist evaluated.",
            trade_id=trade_id,
            severity="INFO" if checklist.final_allowed else "WARNING",
            details={
                "checklist_id": checklist.checklist_id,
                "allowed": checklist.final_allowed,
                "blocks": checklist.block_reasons,
                "margin": margin.model_dump(mode="json"),
            },
        )
        if not checklist.final_allowed:
            return self._blocked_result(
                request,
                "PRE_ORDER_CHECKLIST_FAILED",
                "; ".join(checklist.block_reasons),
                trade_id=trade_id,
            )
        order_request = self.builder.build_request(intent, checklist)
        if request.simulate_rejection and isinstance(adapter, FakeBrokerAdapter):
            adapter.reject_next = True
        result = adapter.place_order(order_request)
        self.results.append(result)
        self.duplicates.record(order_request.idempotency_key)
        local = self._store_local_order(order_request, result)
        self.events.record(
            "ORDER_ATTEMPT_STORED",
            result.status_message,
            trade_id=trade_id,
            order_id=result.broker_order_id,
            severity="INFO" if result.accepted_by_adapter else "DANGER",
            details=result.model_dump(mode="json"),
        )
        if (
            role is BrokerOrderRole.ENTRY
            and result.accepted_by_adapter
            and request.execution_mode is BrokerExecutionMode.FAKE_BROKER
        ):
            self.protection.start_entry(
                trade_id,
                decision.selected_side,
                instrument.tradingsymbol,
                order_request.quantity,
                result.broker_order_id,
            )
        if (
            role is BrokerOrderRole.PROTECTIVE_SL
            and result.accepted_by_adapter
            and request.execution_mode is BrokerExecutionMode.FAKE_BROKER
            and result.broker_order_id
        ):
            record = self.protection.records.get(trade_id)
            if record:
                self.protection.mark_sl_pending(trade_id)
                self.protection.confirm_protection(
                    trade_id, result.broker_order_id, order_request.quantity
                )
        elif (
            role is BrokerOrderRole.PROTECTIVE_SL
            and request.execution_mode is BrokerExecutionMode.FAKE_BROKER
        ):
            record = self.protection.records.get(trade_id)
            if record:
                self.protection.protection_failed(
                    trade_id,
                    result.rejection_reason or "Protective SL was not acknowledged.",
                )
                self.kill_switch.trigger("Protective SL placement failed.")
        if (
            request.simulate_partial_fill_quantity
            and isinstance(adapter, FakeBrokerAdapter)
            and result.broker_order_id
        ):
            fill = min(request.simulate_partial_fill_quantity, order_request.quantity)
            self.apply_fake_fill(
                FakeFillRequest(
                    broker_order_id=result.broker_order_id,
                    filled_quantity=fill,
                    average_price=order_request.price or 1,
                )
            )
        del local
        return result

    def apply_fake_fill(self, request: FakeFillRequest) -> CanonicalOrder:
        order = self.fake_adapter.simulate_fill(
            request.broker_order_id,
            request.filled_quantity,
            request.average_price,
        )
        self.local_orders[request.broker_order_id] = order
        if order.order_role == BrokerOrderRole.ENTRY.value:
            record = self.protection.apply_fill(order)
            self.events.record(
                "ENTRY_FILL_CONFIRMED",
                "Fake broker fill applied; protective SL is now required.",
                trade_id=order.trade_id,
                order_id=request.broker_order_id,
                details={
                    "filled_quantity": order.filled_quantity,
                    "pending_quantity": order.pending_quantity,
                    "trade_status": record.status.value,
                },
            )
        return order

    def modify(self, request: BrokerModifyRequest) -> BrokerOrderResult:
        if request.execution_mode in {
            BrokerExecutionMode.REAL_LOCKED,
            BrokerExecutionMode.REAL_ENABLED,
        }:
            result = self.real_adapter.modify_order(request)
            self.results.append(result)
            return result
        order = self.local_orders.get(request.broker_order_id)
        if order is None:
            return self.fake_adapter.modify_order(request)
        if order.modifications_used >= self.settings.broker_modification_hard_limit:
            return self._mutation_block(order, "Modification hard limit reached.", "MODIFY")
        result = self.fake_adapter.modify_order(request)
        if result.accepted_by_adapter:
            updated = self.fake_adapter.orders[request.broker_order_id]
            self.local_orders[request.broker_order_id] = updated
            if updated.modifications_used >= self.settings.broker_modification_warning_threshold:
                result = result.model_copy(
                    update={"warnings": ["Modification warning threshold reached."]}
                )
        self.results.append(result)
        return result

    def cancel(self, request: BrokerCancelRequest) -> BrokerOrderResult:
        if request.execution_mode in {
            BrokerExecutionMode.REAL_LOCKED,
            BrokerExecutionMode.REAL_ENABLED,
        }:
            result = self.real_adapter.cancel_order(request)
            self.results.append(result)
            return result
        order = self.local_orders.get(request.broker_order_id)
        if (
            order
            and order.order_role == BrokerOrderRole.PROTECTIVE_SL.value
            and not request.replacement_protective_sl_order_id
        ):
            return self._mutation_block(
                order,
                "Protective SL cancellation requires confirmed replacement.",
                "CANCEL",
            )
        result = self.fake_adapter.cancel_order(request)
        if result.accepted_by_adapter:
            self.local_orders[request.broker_order_id] = self.fake_adapter.orders[
                request.broker_order_id
            ]
        self.results.append(result)
        return result

    def real_locked_place(self, request: BrokerWorkflowRequest) -> BrokerOrderResult:
        decision = request.strategy_decision or self.trade_strategy.get_latest_decision()
        instruction = request.instruction or self._instruction(decision, request.order_role)
        trade_id = request.trade_id or "REAL_LOCKED"
        dummy = BrokerOrderRequest(
            idempotency_key="REAL_LOCKED",
            intent_id=instruction.instruction_id,
            trade_id=trade_id,
            order_role=request.order_role,
            tradingsymbol=(
                request.selected_contract.tradingsymbol
                if request.selected_contract
                else "UNAVAILABLE"
            ),
            transaction_type="BUY" if request.order_role is BrokerOrderRole.ENTRY else "SELL",
            order_type="LIMIT",
            quantity=request.quantity or 1,
            price=request.price or 1,
            tag="TPREALLOCK",
            execution_mode=BrokerExecutionMode.REAL_LOCKED,
            dry_run_only=True,
            safety_checklist_id="REAL_LOCKED",
        )
        result = self.real_adapter.place_order(dummy)
        self.results.append(result)
        self.events.record(
            "REAL_ORDER_BLOCKED",
            result.status_message,
            trade_id=trade_id,
            severity="DANGER",
        )
        return result

    def list_orders(self) -> list[CanonicalOrder]:
        return list(self.local_orders.values())

    def list_trades(self) -> list[TradeExecutionRecord]:
        return list(self.protection.records.values())

    def list_events(self) -> list[ExecutionEvent]:
        return self.events.list()

    def reconcile(self, snapshot: BrokerSnapshotBundle | None = None) -> ReconciliationReport:
        broker = snapshot or BrokerSnapshotBundle(
            orders=self.fake_adapter.get_orderbook(),
            trades=self.fake_adapter.get_tradebook(),
            positions=self.fake_adapter.get_positions(),
            available_margin=self.fake_adapter.available_margin,
        )
        report = self.reconciliation.reconcile(self.list_orders(), self.list_trades(), broker)
        self.latest_reconciliation = report
        self.events.record(
            "RECONCILIATION_COMPLETED",
            f"Reconciliation status: {report.status.value}.",
            severity="WARNING" if report.blocks_new_entries else "INFO",
            details=report.model_dump(mode="json"),
        )
        return report

    def run_crash_recovery(self) -> CrashRecoveryReport:
        report = CrashRecoveryEngine.run(self.list_orders(), self.list_trades())
        self.latest_recovery = report
        if report.emergency_action_required:
            self.kill_switch.trigger("Crash recovery found unprotected quantity.")
        self.events.record(
            "CRASH_RECOVERY_COMPLETED",
            f"Crash recovery status: {report.status.value}.",
            severity="DANGER" if report.blocks_new_entries else "INFO",
            details=report.model_dump(mode="json"),
        )
        return report

    def manual_intervention_status(self) -> dict[str, object]:
        return {
            "detected": self.latest_reconciliation.manual_intervention_detected,
            "blocks_new_entries": self.latest_reconciliation.blocks_new_entries,
            "reasons": self.latest_reconciliation.reasons,
        }

    def trigger_kill_switch(self, reason: str) -> KillSwitchState:
        state = self.kill_switch.trigger(reason)
        self.events.record("KILL_SWITCH_TRIGGERED", reason, severity="CRITICAL")
        return state

    def reset_kill_switch(self) -> KillSwitchState:
        safe = (
            not self.protection.active_records()
            and not self.get_execution_state().pending_order_exists
            and not self.latest_reconciliation.blocks_new_entries
        )
        state = self.kill_switch.reset(safe_state=safe)
        self.events.record("KILL_SWITCH_RESET", "Kill switch reset.")
        return state

    def reject_order_attempt(self, reason: str) -> ApiResponse:
        self.events.record("ORDER_ATTEMPT_BLOCKED", reason, severity="WARNING")
        return ApiResponse(
            success=False,
            error_code="PHASE_2_LOCKED",
            message="Real broker execution is locked in Phase 9.",
            data={"reason": reason, "real_order_allowed": False},
        )

    def _adapter(self, mode: BrokerExecutionMode) -> BrokerAdapter:
        if mode is BrokerExecutionMode.DRY_RUN:
            return self.dry_run_adapter
        if mode is BrokerExecutionMode.FAKE_BROKER:
            if self.settings.environment not in {"development", "test"}:
                raise ValueError("Fake broker is development/test only.")
            return self.fake_adapter
        return self.real_adapter

    @staticmethod
    def _instruction(decision: TradeStrategyDecision, role: BrokerOrderRole) -> Module3Instruction:
        if role is BrokerOrderRole.ENTRY:
            return decision.module3_entry_instruction
        if role is BrokerOrderRole.PROTECTIVE_SL:
            sl = decision.initial_sl_plan
            return Module3Instruction(
                instruction_type=InstructionType.PLACE_PROTECTIVE_SL_AFTER_FILL,
                side=decision.selected_side,
                order_role=role.value,
                intended_action="Place protective SELL SL after confirmed fill.",
                protective_sl_plan=(
                    sl.model_dump(mode="json") if isinstance(sl, InitialSLPlan) else {}
                ),
                max_exit_modifications=10,
                reason_summary=["Protect broker-confirmed filled quantity."],
            )
        return decision.module3_exit_instruction.model_copy(
            update={
                "instruction_type": (
                    InstructionType.REQUEST_EMERGENCY_EXIT
                    if role is BrokerOrderRole.EMERGENCY_EXIT
                    else InstructionType.EXIT_USING_CONTROLLED_SELL_LIMIT
                ),
                "order_role": role.value,
            }
        )

    def _store_local_order(
        self, request: BrokerOrderRequest, result: BrokerOrderResult
    ) -> CanonicalOrder:
        order_id = result.broker_order_id or f"LOCAL_{request.request_id}"
        order = CanonicalOrder(
            order_id=order_id,
            broker_order_id=result.broker_order_id,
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
            status=result.broker_status or result.local_order_status.value,
            local_status=result.local_order_status,
            filled_quantity=result.filled_quantity,
            pending_quantity=result.pending_quantity,
            average_price=result.average_price,
            rejection_reason=result.rejection_reason,
            tag=request.tag,
            created_time=result.created_at,
            updated_time=result.updated_at,
            source_mode=request.execution_mode.value,
        )
        self.local_orders[order_id] = order
        return order

    def _blocked_result(
        self,
        request: BrokerWorkflowRequest,
        category: str,
        reason: str,
        *,
        trade_id: str | None = None,
    ) -> BrokerOrderResult:
        result = BrokerOrderResult(
            request_id=f"BLOCK_{uuid4().hex[:10]}",
            intent_id=(
                request.instruction.instruction_id if request.instruction else "NO_INSTRUCTION"
            ),
            trade_id=trade_id or request.trade_id or "UNAVAILABLE",
            adapter_name="BrokerExecutionService",
            execution_mode=request.execution_mode,
            action="PLACE",
            local_order_status=LocalOrderStatus.REJECTED,
            status_message=reason,
            rejection_reason=reason,
            rejection_category=category,
            real_order_sent=False,
            dry_run=request.execution_mode is BrokerExecutionMode.DRY_RUN,
            fake_order=request.execution_mode is BrokerExecutionMode.FAKE_BROKER,
        )
        self.results.append(result)
        self.events.record(
            "ORDER_ATTEMPT_BLOCKED",
            reason,
            trade_id=result.trade_id,
            severity="WARNING",
            details={"category": category},
        )
        return result

    def _mutation_block(self, order: CanonicalOrder, reason: str, action: str) -> BrokerOrderResult:
        result = BrokerOrderResult(
            request_id=order.request_id or order.order_id or "UNKNOWN",
            intent_id=order.idempotency_key or order.order_id or "UNKNOWN",
            trade_id=order.trade_id,
            adapter_name="BrokerExecutionService",
            execution_mode=BrokerExecutionMode.FAKE_BROKER,
            action=action,
            broker_order_id=order.broker_order_id,
            local_order_status=LocalOrderStatus.REJECTED,
            status_message=reason,
            rejection_reason=reason,
            rejection_category="SAFETY_GUARD",
            fake_order=True,
            dry_run=False,
        )
        self.results.append(result)
        return result
