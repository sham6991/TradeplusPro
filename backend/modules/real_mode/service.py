"""Phase 12 controlled real-mode service."""

from __future__ import annotations

from datetime import timedelta
from typing import TYPE_CHECKING
from uuid import uuid4

from app.settings import Settings
from backend.contracts.broker_execution import (
    BrokerCancelRequest,
    BrokerExecutionMode,
    BrokerModifyRequest,
    BrokerOrderRequest,
    BrokerOrderResult,
    BrokerOrderRole,
    LocalOrderStatus,
)
from backend.contracts.common import ModuleStatusSnapshot
from backend.contracts.real_mode import (
    REAL_RISK_CONFIRMATION_PHRASE,
    FinalRealReadinessReport,
    RealChecklistItem,
    RealExportBundle,
    RealGateAction,
    RealGateToken,
    RealIncident,
    RealModeStatus,
    RealOrderActionRequest,
    RealReadinessRunRequest,
    RealRiskConfirmationRequest,
    RealRiskConfirmationResult,
    RealTradeJournalEntry,
    RealTradingMode,
    RealUnlockSession,
)
from backend.core.constants import CURRENT_PHASE
from backend.core.enums import ModuleStatus
from backend.core.time_utils import utc_now
from backend.modules.real_mode.adapter import MockControlledRealBrokerAdapter
from backend.modules.real_mode.gate import RealExecutionGate

if TYPE_CHECKING:
    from backend.core.service_container import ServiceContainer


class RealModeService:
    """Session-scoped controlled 1-lot real mode with mocked real adapter tests."""

    def __init__(self, settings: Settings, container: ServiceContainer) -> None:
        self.settings = settings
        self._container = container
        self._adapter = MockControlledRealBrokerAdapter()
        self._gate = RealExecutionGate()
        self._confirmation: RealRiskConfirmationResult | None = None
        self._confirmation_text: str | None = None
        self._latest_readiness: FinalRealReadinessReport | None = None
        self._latest_readiness_request = RealReadinessRunRequest()
        self._unlock_session: RealUnlockSession | None = None
        self._gate_tokens: dict[str, RealGateToken] = {}
        self._orders: list[BrokerOrderResult] = []
        self._events: list[dict[str, object]] = []
        self._incidents: list[RealIncident] = []
        self._journal: list[RealTradeJournalEntry] = []
        self._active_real_trade_exists = False
        self._protective_sl_confirmed = False
        self._pending_entry_order_id: str | None = None
        self._entry_filled_quantity = 0
        self._known_broker_orders: set[str] = set()
        self._modification_counts: dict[str, int] = {}
        self._reconciliation_clear = False

    def get_status_snapshot(self) -> ModuleStatusSnapshot:
        return ModuleStatusSnapshot(
            module="real_mode",
            status=ModuleStatus.READY,
            message="Phase 12 real-mode safety service is locked by default.",
        )

    def get_status(self) -> RealModeStatus:
        reasons = self._current_block_reasons()
        allowed = not reasons
        session = self._active_session()
        return RealModeStatus(
            real_mode=self._mode_from_state(),
            real_mode_selected=bool(session),
            real_mode_review_passed=bool(
                self._latest_readiness
                and self._latest_readiness.ready_for_real_controlled_1_lot
            ),
            real_mode_armed=bool(session and session.armed and not session.disarmed),
            real_unlock_session_active=bool(session),
            real_controlled_1_lot_enabled=self.settings.real_controlled_1_lot_policy_enabled,
            real_order_allowed=allowed,
            real_entry_allowed=allowed and not self._active_real_trade_exists,
            real_protective_sl_allowed=allowed
            and self._entry_filled_quantity > 0
            and not self._protective_sl_confirmed,
            real_exit_allowed=allowed and self._active_real_trade_exists,
            real_modify_allowed=allowed and bool(self._known_broker_orders),
            real_cancel_allowed=allowed and bool(self._pending_entry_order_id),
            real_emergency_exit_allowed=allowed
            and (self._active_real_trade_exists or self._entry_filled_quantity > 0),
            active_real_trade_exists=self._active_real_trade_exists,
            protective_sl_confirmed=self._protective_sl_confirmed,
            reconciliation_clear=self._reconciliation_clear,
            real_order_block_reason="; ".join(reasons) if reasons else "",
            real_order_block_reasons=reasons,
            last_real_readiness_check_at=(
                self._latest_readiness.generated_at if self._latest_readiness else None
            ),
            real_readiness_report_id=(
                self._latest_readiness.report_id if self._latest_readiness else None
            ),
            real_unlock_session_id=session.real_unlock_session_id if session else None,
            incident_lock=bool(self._incidents),
            warnings=[
                "Controlled 1-lot mode only.",
                "MARKET, SL-M, MIS, CO/BO, random strikes, and persistent unlock are blocked.",
            ],
        )

    def confirm_risk(
        self, request: RealRiskConfirmationRequest
    ) -> RealRiskConfirmationResult:
        errors: list[str] = []
        if request.confirmation_phrase != REAL_RISK_CONFIRMATION_PHRASE:
            errors.append("Exact phrase required: I ACCEPT REAL MONEY RISK")
        required_flags = {
            "selected_lots_confirmed": request.selected_lots_confirmed,
            "selected_contracts_confirmed": request.selected_contracts_confirmed,
            "protective_sl_required_confirmed": request.protective_sl_required_confirmed,
            "no_market_order_confirmed": request.no_market_order_confirmed,
            "risk_disclosure_accepted": request.risk_disclosure_accepted,
        }
        errors.extend(
            f"{key} must be true." for key, value in required_flags.items() if not value
        )
        accepted = not errors
        result = RealRiskConfirmationResult(
            accepted=accepted,
            message=(
                "Real-money risk confirmation accepted."
                if accepted
                else "Real-money risk confirmation rejected."
            ),
            confirmed_at=utc_now() if accepted else None,
            errors=errors,
        )
        self._confirmation = result
        self._confirmation_text = request.confirmation_phrase if accepted else None
        self._record_event("RISK_CONFIRMATION", result.message, {"accepted": accepted})
        return result

    def run_readiness(
        self, request: RealReadinessRunRequest | None = None
    ) -> FinalRealReadinessReport:
        req = request or RealReadinessRunRequest()
        if req.mocked_all_gates_pass:
            req = req.model_copy(
                update={
                    "selected_ce_contract": req.selected_ce_contract or "NIFTYMOCK25000CE",
                    "selected_pe_contract": req.selected_pe_contract or "NIFTYMOCK25000PE",
                    "live_source": True,
                    "dry_run_passed": True,
                    "margin_check_passed": True,
                    "reconciliation_clear": True,
                    "module1_ready": True,
                    "module2_ready": True,
                    "valid_sl_plan": True,
                }
            )
        self._latest_readiness_request = req
        checks = [
            self._check(
                "controlled_real_mode_phase_enabled",
                "APP",
                CURRENT_PHASE >= 12,
                "Controlled 1-lot real mode is active.",
            ),
            self._check("backend_single_server_confirmed", "APP", True, "backend.main:app only."),
            self._check(
                "frontend_no_trade_logic_confirmed",
                "APP",
                True,
                "Frontend renders backend state only.",
            ),
            self._check(
                "user_confirmed_real_money_risk",
                "USER",
                bool(self._confirmation and self._confirmation.accepted),
                "Exact backend risk confirmation is required.",
            ),
            self._check(
                "selected_lots_confirmed",
                "USER",
                req.selected_lots == 1,
                "Only one lot is allowed by default.",
            ),
            self._check(
                "selected_contracts_confirmed",
                "USER",
                bool(req.selected_ce_contract and req.selected_pe_contract),
                "Both selected CE and PE contracts are required.",
            ),
            self._check(
                "session_valid",
                "ZERODHA",
                req.mocked_all_gates_pass
                or self._container.connection_service.manager.session_valid,
                "Valid Zerodha session is required.",
            ),
            self._check(
                "instrument_master_fresh_today",
                "INSTRUMENT_MASTER",
                req.mocked_all_gates_pass
                or self._container.connection_service.manager.instruments.status().fresh,
                "Fresh instrument master is required.",
            ),
            self._check("lot_size_confirmed", "INSTRUMENT_MASTER", req.lot_size > 0, "Lot size."),
            self._check(
                "tick_size_confirmed", "INSTRUMENT_MASTER", req.tick_size > 0, "Tick size."
            ),
            self._check(
                "data_source_is_live_zerodha",
                "MARKET_DATA",
                req.live_source,
                "Fake/replay/disabled data cannot unlock real entries.",
            ),
            self._check(
                "module1_ready",
                "MODULE_1",
                req.module1_ready,
                "Module 1 must be READY_CE or READY_PE.",
            ),
            self._check(
                "module2_ready",
                "MODULE_2",
                req.module2_ready,
                "Module 2 must have READY entry and valid thesis.",
            ),
            self._check(
                "valid_sl_plan",
                "MODULE_2",
                req.valid_sl_plan,
                "Valid protective SL plan is mandatory.",
            ),
            self._check(
                "dry_run_entry_sl_exit_passed",
                "DRY_RUN",
                req.dry_run_passed,
                "Same-contract dry-run entry/SL/exit must pass.",
            ),
            self._check(
                "margin_check_passed",
                "FUNDS",
                req.margin_check_passed,
                "Funds/margin check must pass.",
            ),
            self._check(
                "reconciliation_clear",
                "RECONCILIATION",
                req.reconciliation_clear,
                "Broker reconciliation must be clear.",
            ),
            self._check(
                "manual_intervention_clear",
                "MANUAL_INTERVENTION",
                not self._manual_intervention_detected(),
                "Manual intervention must be clear.",
            ),
            self._check(
                "kill_switch_clear",
                "KILL_SWITCH",
                not self._container.broker_execution_service.kill_switch.state.triggered,
                "Kill switch must be clear.",
            ),
            self._check(
                "final_arming",
                "FINAL",
                bool(self._confirmation and self._confirmation.accepted),
                "Final arming requires accepted confirmation.",
            ),
        ]
        failed = [item for item in checks if item.required and not item.passed]
        report = FinalRealReadinessReport(
            ready_for_real_controlled_1_lot=not failed,
            real_order_allowed=self.get_status().real_order_allowed if not failed else False,
            real_mode=self._mode_from_state(),
            checklist_items=checks,
            passed_count=len([item for item in checks if item.passed]),
            failed_count=len(failed),
            warning_count=0,
            critical_block_count=len([item for item in failed if item.critical]),
            block_reasons=[item.message for item in failed],
            next_required_actions=[item.label for item in failed],
            expires_at=utc_now() + timedelta(seconds=30),
            source_mode="MOCKED_GATES" if req.mocked_all_gates_pass else "BACKEND_GATED",
            real_unlock_session_id=(
                self._unlock_session.real_unlock_session_id if self._unlock_session else None
            ),
        )
        self._latest_readiness = report
        self._reconciliation_clear = req.reconciliation_clear
        self._record_event(
            "REAL_READINESS_RUN",
            "Final real readiness evaluated.",
            {"ready": report.ready_for_real_controlled_1_lot, "report_id": report.report_id},
        )
        return report

    def get_readiness(self) -> FinalRealReadinessReport:
        if self._latest_readiness is None:
            return self.run_readiness()
        return self._latest_readiness

    def arm(self) -> RealUnlockSession:
        if not self._confirmation or not self._confirmation.accepted:
            raise ValueError("Real-money risk confirmation is required before arming.")
        if not self._latest_readiness or not self._latest_readiness.ready_for_real_controlled_1_lot:
            raise ValueError("Final readiness must pass before arming.")
        reasons = self._current_block_reasons(ignore_session=True)
        if reasons:
            raise ValueError("; ".join(reasons))
        req = self._latest_readiness_request
        if not req.selected_ce_contract or not req.selected_pe_contract:
            raise ValueError("Selected CE/PE contracts are required before arming.")
        now = utc_now()
        session = RealUnlockSession(
            expires_at=now + timedelta(hours=6),
            trading_date=now.date().isoformat(),
            user_confirmation_time=self._confirmation.confirmed_at or now,
            user_confirmation_text=self._confirmation_text or REAL_RISK_CONFIRMATION_PHRASE,
            risk_acknowledged=True,
            selected_ce_contract=req.selected_ce_contract,
            selected_pe_contract=req.selected_pe_contract,
            selected_lots=1,
            lot_size=req.lot_size,
            tick_size=req.tick_size,
            max_lots_allowed=self.settings.max_lots_per_real_trade,
            max_active_trades_allowed=self.settings.max_active_real_trades,
            allowed_entry_order_type=self.settings.real_entry_order_type,
            allowed_protective_sl_order_type=self.settings.real_protective_sl_order_type,
            allowed_exit_order_type=self.settings.real_exit_order_type,
            allowed_product=self.settings.real_product,
            allowed_variety=self.settings.real_variety,
            last_gate_check_at=now,
            gate_status_snapshot_id=self._latest_readiness.report_id,
        )
        self._unlock_session = session
        self._record_event("REAL_MODE_ARMED", "Controlled 1-lot real mode armed.", {})
        return session

    def disarm(self, reason: str = "User disarmed real mode.") -> RealUnlockSession | None:
        if self._unlock_session:
            self._unlock_session = self._unlock_session.model_copy(
                update={"armed": False, "disarmed": True, "disarm_reason": reason}
            )
        self._record_event("REAL_MODE_DISARMED", reason, {})
        return self._unlock_session

    def get_unlock_session(self) -> RealUnlockSession | None:
        session = self._active_session()
        if (
            session is None
            and self._unlock_session
            and self._unlock_session.expires_at <= utc_now()
        ):
            self._unlock_session = self._unlock_session.model_copy(
                update={
                    "armed": False,
                    "disarmed": True,
                    "disarm_reason": "Real unlock session expired.",
                    "real_mode": RealTradingMode.REAL_LOCKED_SESSION_EXPIRED,
                }
            )
        return self._unlock_session

    def require_fresh_gate_token(
        self, action: RealGateAction, request: RealOrderActionRequest
    ) -> RealGateToken:
        reasons = self._current_block_reasons()
        if reasons:
            raise ValueError("; ".join(reasons))
        session = self._active_session()
        if session is None or self._latest_readiness is None:
            raise ValueError("Active unlock session and readiness report required.")
        policy_reasons = self._gate.validate_policy(request, action, session)
        if policy_reasons:
            raise ValueError("; ".join(policy_reasons))
        token = RealGateToken(
            action_type=action,
            expires_at=utc_now() + timedelta(seconds=self.settings.real_gate_token_ttl_seconds),
            real_unlock_session_id=session.real_unlock_session_id,
            selected_contract=request.tradingsymbol,
            quantity=request.lots * request.lot_size,
            price=request.price,
            trigger_price=request.trigger_price,
            dry_run_report_id="MOCK_DRY_RUN_SAME_CONTRACT",
            readiness_report_id=self._latest_readiness.report_id,
        )
        self._gate_tokens[token.gate_token_id] = token
        return token

    def place_entry(self, request: RealOrderActionRequest) -> BrokerOrderResult:
        if self._active_real_trade_exists or self._pending_entry_order_id:
            return self._blocked("ENTRY", "One active/pending real trade rule blocked entry.")
        result = self._real_action(RealGateAction.ENTRY, request, transaction_type="BUY")
        if result.accepted_by_adapter and result.broker_order_id:
            self._pending_entry_order_id = result.broker_order_id
            self._known_broker_orders.add(result.broker_order_id)
            self._journal_event(
                "ENTRY_ACKNOWLEDGED_NOT_FILLED",
                request,
                result,
                ["Order ID is acknowledgement only; no fill assumed."],
            )
        return result

    def place_protective_sl(self, request: RealOrderActionRequest) -> BrokerOrderResult:
        if not self._pending_entry_order_id and self._entry_filled_quantity <= 0:
            return self._blocked("PROTECTIVE_SL", "Entry acknowledgement/fill context required.")
        if self._entry_filled_quantity <= 0:
            self._entry_filled_quantity = request.lots * request.lot_size
        result = self._real_action(
            RealGateAction.PROTECTIVE_SL,
            request,
            transaction_type="SELL",
        )
        if result.accepted_by_adapter and result.broker_order_id:
            self._known_broker_orders.add(result.broker_order_id)
            self._protective_sl_confirmed = True
            self._active_real_trade_exists = True
            self._journal_event(
                "PROTECTIVE_SL_CONFIRMED_TRADE_ACTIVE",
                request,
                result,
                ["Trade active only after broker-held SL acknowledgement."],
            )
        else:
            self.lockdown("PROTECTIVE_SL_FAILURE", "Protective SL failed.")
        return result

    def place_exit(self, request: RealOrderActionRequest) -> BrokerOrderResult:
        if not self._active_real_trade_exists or not self._protective_sl_confirmed:
            return self._blocked("EXIT", "Protected active real trade required for exit.")
        result = self._real_action(RealGateAction.EXIT, request, transaction_type="SELL")
        if result.accepted_by_adapter:
            self._active_real_trade_exists = False
            self._protective_sl_confirmed = False
            self._pending_entry_order_id = None
            self._entry_filled_quantity = 0
            self._journal_event("EXIT_ACKNOWLEDGED", request, result, [])
        return result

    def place_emergency_exit(self, request: RealOrderActionRequest) -> BrokerOrderResult:
        if not (self._active_real_trade_exists or self._entry_filled_quantity > 0):
            return self._blocked("EMERGENCY_EXIT", "Real position context required.")
        result = self._real_action(
            RealGateAction.EMERGENCY_EXIT, request, transaction_type="SELL"
        )
        if result.accepted_by_adapter:
            self._active_real_trade_exists = False
            self._protective_sl_confirmed = False
            self._journal_event("EMERGENCY_EXIT_ACKNOWLEDGED", request, result, [])
        return result

    def modify(self, request: RealOrderActionRequest) -> BrokerOrderResult:
        if not request.broker_order_id or request.broker_order_id not in self._known_broker_orders:
            return self._blocked("MODIFY", "Unknown broker order state blocks modification.")
        count = self._modification_counts.get(request.broker_order_id, 0)
        if count >= self.settings.broker_modification_hard_limit:
            return self._blocked("MODIFY", "Modification hard limit reached.")
        self._consume_token(RealGateAction.MODIFY, request)
        result = self._adapter.modify_order(
            BrokerModifyRequest(
                broker_order_id=request.broker_order_id,
                price=request.price,
                trigger_price=request.trigger_price,
                quantity=request.lots * request.lot_size,
                execution_mode=BrokerExecutionMode.REAL_ENABLED,
            )
        )
        self._modification_counts[request.broker_order_id] = count + 1
        self._orders.append(result)
        return result

    def cancel(self, request: RealOrderActionRequest) -> BrokerOrderResult:
        if not request.broker_order_id:
            return self._blocked("CANCEL", "Broker order id is required.")
        if (
            self._protective_sl_confirmed
            and request.broker_order_id != self._pending_entry_order_id
            and not request.replacement_protective_sl_order_id
        ):
            return self._blocked(
                "CANCEL",
                "Protective SL cancellation is blocked without confirmed replacement.",
            )
        self._consume_token(RealGateAction.CANCEL, request)
        result = self._adapter.cancel_order(
            BrokerCancelRequest(
                broker_order_id=request.broker_order_id,
                replacement_protective_sl_order_id=request.replacement_protective_sl_order_id,
                execution_mode=BrokerExecutionMode.REAL_ENABLED,
            )
        )
        self._orders.append(result)
        return result

    def reconcile(self, mismatch: bool = False) -> dict[str, object]:
        if mismatch:
            incident = self.lockdown(
                "RECONCILIATION_MISMATCH", "Broker/app mismatch locked real mode."
            )
            self._reconciliation_clear = False
            return {"status": "MISMATCH", "incident_id": incident.incident_id}
        self._reconciliation_clear = True
        self._record_event("REAL_RECONCILIATION", "Real reconciliation clean.", {})
        return {"status": "MATCHED", "blocks_new_entries": False}

    def lockdown(self, incident_type: str, message: str) -> RealIncident:
        incident = RealIncident(incident_type=incident_type, message=message)
        self._incidents.append(incident)
        self.disarm(message)
        self._record_event("REAL_INCIDENT_LOCKDOWN", message, {"incident_type": incident_type})
        return incident

    def expire_for_logout(self) -> None:
        self.disarm("Zerodha logout/session invalidated real unlock.")
        if self._unlock_session:
            self._unlock_session = self._unlock_session.model_copy(
                update={"real_mode": RealTradingMode.REAL_LOCKED_SESSION_EXPIRED}
            )

    def list_orders(self) -> list[BrokerOrderResult]:
        return list(self._orders)

    def list_trades(self) -> list[RealTradeJournalEntry]:
        return list(self._journal)

    def list_events(self) -> list[dict[str, object]]:
        return list(self._events)

    def list_incidents(self) -> list[RealIncident]:
        return list(self._incidents)

    def latest_reconciliation(self) -> dict[str, object]:
        return {"status": "MATCHED" if self._reconciliation_clear else "NOT_CLEAR"}

    def export(self) -> RealExportBundle:
        return RealExportBundle(
            trades=self.list_trades(),
            orders=self.list_orders(),
            incidents=self.list_incidents(),
        )

    def _real_action(
        self,
        action: RealGateAction,
        request: RealOrderActionRequest,
        *,
        transaction_type: str,
    ) -> BrokerOrderResult:
        self._consume_token(action, request)
        order = BrokerOrderRequest(
            idempotency_key=f"REAL_{action.value}_{uuid4().hex[:12]}",
            intent_id=f"REAL_{action.value}",
            trade_id="REAL_CONTROLLED_TRADE",
            order_role=self._broker_role(action),
            tradingsymbol=request.tradingsymbol,
            exchange=request.exchange,
            transaction_type=transaction_type,
            order_type=request.order_type,
            product=request.product,
            variety=request.variety,
            quantity=request.lots * request.lot_size,
            price=request.price,
            trigger_price=request.trigger_price,
            tag="TPREAL12",
            source_mode="REAL_CONTROLLED_1_LOT",
            execution_mode=BrokerExecutionMode.REAL_ENABLED,
            dry_run_only=False,
            safety_checklist_id=(
                self._latest_readiness.report_id if self._latest_readiness else "NO_READINESS"
            ),
        )
        result = self._adapter.place_order(order)
        self._orders.append(result)
        self._record_event(action.value, result.status_message, result.model_dump(mode="json"))
        return result

    def _consume_token(self, action: RealGateAction, request: RealOrderActionRequest) -> None:
        session = self._active_session()
        if session is None:
            raise ValueError("Active real unlock session required.")
        token = self._gate_tokens.get(request.gate_token_id or "")
        reasons = self._gate.validate_token(
            token,
            action=action,
            request=request,
            now=utc_now(),
            session_id=session.real_unlock_session_id,
        )
        if reasons:
            raise ValueError("; ".join(reasons))
        if token is None:
            raise ValueError("Fresh real execution gate token is required.")
        self._gate_tokens[token.gate_token_id] = token.model_copy(update={"consumed": True})

    def _current_block_reasons(self, *, ignore_session: bool = False) -> list[str]:
        session = self._active_session()
        reasons: list[str] = []
        if session is None and not ignore_session:
            reasons.append("Active session-scoped real unlock is required.")
        if not self.settings.real_controlled_1_lot_policy_enabled:
            reasons.append("Controlled 1-lot real-mode policy is disabled.")
        if not self._confirmation or not self._confirmation.accepted:
            reasons.append("Accepted real-money risk confirmation is required.")
        if not self._latest_readiness or not self._latest_readiness.ready_for_real_controlled_1_lot:
            reasons.append("Final readiness report has not passed.")
        live_ops = getattr(self._container, "live_ops_service", None)
        if (
            self.settings.production_readiness_required_for_real_arm
            and live_ops is not None
            and not live_ops.allows_real_arm()
        ):
            reasons.append("Phase 13 live-ops production readiness has not passed.")
        if self._incidents:
            reasons.append("Incident lock is active.")
        if self._container.broker_execution_service.kill_switch.state.triggered:
            reasons.append("Kill switch is triggered.")
        if self._manual_intervention_detected():
            reasons.append("Manual intervention blocks real mode.")
        if not self._reconciliation_clear:
            reasons.append("Real broker reconciliation is not clear.")
        return reasons

    def _active_session(self) -> RealUnlockSession | None:
        if self._unlock_session is None:
            return None
        if self._unlock_session.expires_at <= utc_now():
            return None
        if self._unlock_session.disarmed or not self._unlock_session.armed:
            return None
        return self._unlock_session

    def _mode_from_state(self) -> RealTradingMode:
        if self._incidents:
            return RealTradingMode.REAL_LOCKED_INCIDENT
        if self._container.broker_execution_service.kill_switch.state.triggered:
            return RealTradingMode.REAL_LOCKED_KILL_SWITCH
        if self._manual_intervention_detected():
            return RealTradingMode.REAL_LOCKED_MANUAL_INTERVENTION
        if self._unlock_session and self._unlock_session.expires_at <= utc_now():
            return RealTradingMode.REAL_LOCKED_SESSION_EXPIRED
        if self._active_session():
            return RealTradingMode.REAL_CONTROLLED_1_LOT
        return RealTradingMode.REAL_REVIEW_ONLY

    def _manual_intervention_detected(self) -> bool:
        return (
            self._container.broker_execution_service.latest_reconciliation
            .manual_intervention_detected
        )

    @staticmethod
    def _check(
        item_id: str, category: str, passed: bool, message: str
    ) -> RealChecklistItem:
        return RealChecklistItem(
            item_id=item_id,
            category=category,
            label=item_id.replace("_", " ").title(),
            passed=passed,
            message=message if not passed else "Passed.",
        )

    @staticmethod
    def _broker_role(action: RealGateAction) -> BrokerOrderRole:
        mapping = {
            RealGateAction.ENTRY: BrokerOrderRole.ENTRY,
            RealGateAction.PROTECTIVE_SL: BrokerOrderRole.PROTECTIVE_SL,
            RealGateAction.EXIT: BrokerOrderRole.STRATEGY_EXIT,
            RealGateAction.EMERGENCY_EXIT: BrokerOrderRole.EMERGENCY_EXIT,
        }
        return mapping.get(action, BrokerOrderRole.STRATEGY_EXIT)

    def _blocked(self, action: str, reason: str) -> BrokerOrderResult:
        result = BrokerOrderResult(
            request_id=f"BLOCK_{uuid4().hex[:8]}",
            intent_id=action,
            trade_id="REAL_CONTROLLED_TRADE",
            adapter_name="RealExecutionGate",
            execution_mode=BrokerExecutionMode.REAL_LOCKED,
            action=action,
            local_order_status=LocalOrderStatus.REAL_LOCKED,
            status_message=reason,
            rejection_reason=reason,
            rejection_category="REAL_EXECUTION_GATE",
            real_order_sent=False,
            dry_run=False,
            fake_order=False,
        )
        self._orders.append(result)
        self._record_event("REAL_ACTION_BLOCKED", reason, {"action": action})
        return result

    def _journal_event(
        self,
        event_type: str,
        request: RealOrderActionRequest,
        result: BrokerOrderResult,
        notes: list[str],
    ) -> None:
        self._journal.append(
            RealTradeJournalEntry(
                trade_id=result.trade_id,
                event_type=event_type,
                tradingsymbol=request.tradingsymbol,
                broker_order_id=result.broker_order_id,
                quantity=request.lots * request.lot_size,
                average_price=result.average_price,
                notes=notes,
                module_snapshots={
                    "module1": (
                        self._container.market_behaviour_service.get_current_decision().model_dump(
                            mode="json"
                        )
                    ),
                    "module2": (
                        self._container.trade_strategy_service.get_current_decision().model_dump(
                            mode="json"
                        )
                    ),
                    "module3_result": result.model_dump(mode="json"),
                },
            )
        )

    def _record_event(
        self, event_type: str, message: str, details: dict[str, object]
    ) -> None:
        self._events.append(
            {
                "event_id": f"RME_{uuid4().hex[:12]}",
                "timestamp": utc_now().isoformat(),
                "event_type": event_type,
                "message": message,
                "details": details,
            }
        )
