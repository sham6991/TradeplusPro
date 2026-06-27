"""Institutional-style paper broker simulator with no real-order dependency."""

from __future__ import annotations

from datetime import date
from pathlib import Path
from uuid import uuid4

from app.settings import Settings
from backend.contracts.market_data import CanonicalInstrument, CanonicalTick, FreshnessStatus
from backend.contracts.paper_account import (
    PaperAccount,
    PaperAccountStatus,
    PaperLedgerEntry,
    PaperLedgerEventType,
    PaperSession,
    PaperSessionStatus,
)
from backend.contracts.paper_broker import PaperBrokerStatus
from backend.contracts.paper_orders import (
    FillSource,
    PaperFillCheckRequest,
    PaperFillModel,
    PaperFillResult,
    PaperOrder,
    PaperOrderCancelRequest,
    PaperOrderModifyRequest,
    PaperOrderRequest,
    PaperOrderRole,
    PaperOrderStatus,
    PaperOrderType,
    PaperTrade,
    PaperTradeState,
    TransactionType,
)
from backend.contracts.paper_reports import (
    PaperExportRequest,
    PaperExportResult,
    PaperRealReadiness,
    PaperSessionSummary,
    PaperStressTestRequest,
    PaperStressTestResult,
    RealReadinessStatus,
)
from backend.core.audit import AuditService
from backend.core.enums import SafetyLevel
from backend.core.time_utils import utc_now
from backend.modules.connection.service import ConnectionService
from backend.modules.market_data.service import MarketDataService
from backend.modules.paper_broker.charges import PaperChargesEngine
from backend.modules.paper_broker.exporter import PaperResultsExporter
from backend.modules.paper_broker.fill_engine import PaperFillEngine

_CLOSED_ORDER_STATES = {
    PaperOrderStatus.PAPER_ORDER_FILLED,
    PaperOrderStatus.PAPER_ORDER_CANCELLED,
    PaperOrderStatus.PAPER_ORDER_REJECTED,
    PaperOrderStatus.PAPER_SL_LIMIT_FILLED,
    PaperOrderStatus.PAPER_TRADE_CLOSED,
}
_MODIFIABLE_ORDER_STATES = {
    PaperOrderStatus.PAPER_ORDER_OPEN,
    PaperOrderStatus.PAPER_ORDER_PARTIALLY_FILLED,
    PaperOrderStatus.PAPER_ORDER_MODIFIED,
    PaperOrderStatus.PAPER_SL_TRIGGER_PENDING,
    PaperOrderStatus.PAPER_SL_TRIGGERED,
    PaperOrderStatus.PAPER_SL_LIMIT_OPEN,
}


class PaperBrokerManager:
    def __init__(
        self,
        settings: Settings,
        market_data_service: MarketDataService,
        connection_service: ConnectionService,
        audit_service: AuditService,
        *,
        project_root: Path | None = None,
    ) -> None:
        self.settings = settings
        self.market_data = market_data_service
        self.connection = connection_service
        self.audit = audit_service
        self.fill_engine = PaperFillEngine(settings)
        self.charges_engine = PaperChargesEngine()
        self.exporter = PaperResultsExporter(
            project_root or Path(__file__).resolve().parents[3],
            settings.paper_results_save_folder,
        )
        self.account = PaperAccount()
        self.session: PaperSession | None = None
        self.orders: list[PaperOrder] = []
        self.trades: list[PaperTrade] = []
        self.ledger: list[PaperLedgerEntry] = []
        self.closed_session_count = 0
        self._stress_penalty = 0

    def get_status(self) -> PaperBrokerStatus:
        open_orders = [order for order in self.orders if order.status not in _CLOSED_ORDER_STATES]
        warnings: list[str] = []
        if not self.session:
            warnings.append("Reset the virtual balance to start a paper session.")
        if any(order.status is PaperOrderStatus.PAPER_SL_LIMIT_MISSED for order in self.orders):
            warnings.append("A paper SL-limit miss requires recovery review.")
        return PaperBrokerStatus(
            paper_account_active=self.account.status is PaperAccountStatus.ACTIVE,
            paper_account_session_id=self.account.paper_account_session_id,
            active_paper_trade=self.active_trade() is not None,
            open_order_count=len(open_orders),
            real_trading_enabled=self.settings.real_trading_enabled,
            error_locked=self.account.status is PaperAccountStatus.ERROR_LOCKED,
            warnings=warnings,
            message=(
                "Phase 5 PAPER simulator active; real broker order calls are impossible here."
                if self.session
                else "Phase 5 PAPER simulator ready; virtual session not started."
            ),
        )

    def reset_account(
        self, initial_balance: float, reason: str, confirmation: bool
    ) -> PaperAccount:
        if not self.settings.paper_balance_reset_enabled:
            raise ValueError("Paper balance reset is disabled.")
        if not confirmation:
            raise ValueError("Paper balance reset requires explicit confirmation.")
        if initial_balance <= 0:
            raise ValueError("Paper balance must be greater than zero.")
        if self.active_trade() or self._has_unresolved_orders():
            raise ValueError("Paper balance reset is blocked by active trade/order state.")
        if self.account.status is PaperAccountStatus.ERROR_LOCKED:
            raise ValueError("Paper account is error locked.")
        old_balance = self.account.current_balance
        if self.session and self.session.status is PaperSessionStatus.ACTIVE:
            self._close_session_internal()
        self.orders = []
        self.trades = []
        self.ledger = []
        session_id = f"PAPER_ACC_{utc_now().strftime('%Y%m%d_%H%M%S')}_{uuid4().hex[:6]}"
        snapshot = {
            key: value
            for key, value in self.settings.model_dump(mode="json").items()
            if key.startswith("paper_") or key.startswith("allow_paper_")
        }
        self.session = PaperSession(
            paper_account_session_id=session_id,
            initial_balance=initial_balance,
            fill_model=self.settings.paper_fill_model,
            session_notes=reason,
            locked_settings_snapshot=snapshot,
        )
        self.account = PaperAccount(
            status=PaperAccountStatus.ACTIVE,
            paper_account_session_id=session_id,
            initial_balance=round(initial_balance, 2),
            current_balance=round(initial_balance, 2),
            available_balance=round(initial_balance, 2),
        )
        self._ledger(PaperLedgerEventType.PAPER_SESSION_CREATED, notes="New PAPER session.")
        self._ledger(
            PaperLedgerEventType.BALANCE_RESET,
            notes=reason,
            details={"old_balance": old_balance, "new_balance": initial_balance},
        )
        self._audit(
            "PAPER_BALANCE_RESET",
            "Virtual paper balance reset.",
            {"old_balance": old_balance, "new_balance": initial_balance},
        )
        return self.account

    def close_session(self, confirmation: bool) -> PaperSession:
        if not confirmation:
            raise ValueError("Paper session close requires confirmation.")
        if self.session is None:
            raise ValueError("No paper session exists.")
        if self.active_trade() or self._has_unresolved_orders():
            raise ValueError("Paper session cannot close with unresolved orders or trades.")
        return self._close_session_internal()

    def submit(self, request: PaperOrderRequest) -> PaperOrder:
        order = self._new_order(request)
        self.orders.append(order)
        self._ledger(
            PaperLedgerEventType.ORDER_REQUESTED,
            order_id=order.paper_order_id,
            notes="PAPER order requested.",
        )
        rejection = self._validate(order)
        if rejection:
            return self._reject(order, *rejection)
        order = order.model_copy(
            update={
                "status": (
                    PaperOrderStatus.PAPER_SL_TRIGGER_PENDING
                    if order.order_type is PaperOrderType.SL
                    else PaperOrderStatus.PAPER_ORDER_OPEN
                ),
                "updated_time": utc_now(),
            }
        )
        self._replace_order(order)
        self._ledger(
            PaperLedgerEventType.ORDER_VALIDATED,
            order_id=order.paper_order_id,
            notes="PAPER order passed local validation.",
        )
        if order.order_role is PaperOrderRole.ENTRY:
            block = order.price * order.pending_quantity
            self._set_blocked_premium(self.account.blocked_premium + block)
            self._ledger(
                PaperLedgerEventType.PREMIUM_BLOCKED,
                order_id=order.paper_order_id,
                notes="Virtual option premium reserved.",
                details={"amount": round(block, 2)},
            )
        if order.order_type is PaperOrderType.SL:
            return order
        tick = self._latest_tick(order.instrument_token)
        result = self.fill_engine.simulate(order, tick)
        return self._apply_fill(order, result)

    def cancel(self, request: PaperOrderCancelRequest) -> PaperOrder:
        order = self._find_order(request.paper_order_id)
        if order.status not in _MODIFIABLE_ORDER_STATES:
            raise ValueError("Only open or pending paper orders can be cancelled.")
        if order.order_role is PaperOrderRole.PROTECTIVE_SL and self.active_trade():
            raise ValueError("Active protective SL cannot be cancelled while trade is open.")
        if order.order_role is PaperOrderRole.ENTRY and order.pending_quantity:
            self._set_blocked_premium(
                max(0, self.account.blocked_premium - order.price * order.pending_quantity)
            )
        cancelled = order.model_copy(
            update={
                "status": PaperOrderStatus.PAPER_ORDER_CANCELLED,
                "cancelled_quantity": order.pending_quantity,
                "pending_quantity": 0,
                "cancelled_time": utc_now(),
                "updated_time": utc_now(),
                "notes": request.reason,
                "simulated_latency_ms": self._latency("cancel"),
            }
        )
        self._replace_order(cancelled)
        self._ledger(
            PaperLedgerEventType.ORDER_CANCELLED,
            order_id=order.paper_order_id,
            notes=request.reason,
        )
        return cancelled

    def modify(self, request: PaperOrderModifyRequest) -> PaperOrder:
        order = self._find_order(request.paper_order_id)
        if order.status not in _MODIFIABLE_ORDER_STATES:
            raise ValueError("Paper order state does not allow modification.")
        if order.modifications_used >= 10:
            raise ValueError("Application paper modification limit of 10 reached.")
        instrument = self._instrument(order.instrument_token)
        if instrument is None or instrument.tick_size is None:
            raise ValueError("Instrument tick size is unavailable.")
        if not self._tick_aligned(request.price, instrument.tick_size):
            raise ValueError("Modified price is not tick-size aligned.")
        if order.order_type is PaperOrderType.SL:
            trigger = request.trigger_price or order.trigger_price
            if trigger is None or request.price > trigger:
                raise ValueError("SELL SL limit price must not exceed trigger price.")
        if order.order_role is PaperOrderRole.ENTRY and order.pending_quantity:
            old_block = order.price * order.pending_quantity
            new_block = request.price * order.pending_quantity
            if self.account.available_balance + old_block < new_block:
                raise ValueError("Modified paper entry exceeds available balance.")
            self._set_blocked_premium(self.account.blocked_premium - old_block + new_block)
        modified = order.model_copy(
            update={
                "price": request.price,
                "trigger_price": request.trigger_price or order.trigger_price,
                "status": PaperOrderStatus.PAPER_ORDER_MODIFIED,
                "modifications_used": order.modifications_used + 1,
                "updated_time": utc_now(),
                "simulated_latency_ms": self._latency("modify"),
                "notes": (
                    "Modification warning: application limit is 10."
                    if order.modifications_used + 1 >= 8
                    else order.notes
                ),
            }
        )
        self._replace_order(modified)
        self._ledger(
            PaperLedgerEventType.ORDER_MODIFIED,
            order_id=modified.paper_order_id,
            notes="PAPER order modified.",
            details={"warning": modified.modifications_used >= 8},
        )
        return modified

    def process_open_orders(self) -> list[PaperOrder]:
        processed: list[PaperOrder] = []
        for order in list(self.orders):
            if order.status not in _MODIFIABLE_ORDER_STATES:
                continue
            tick = self._latest_tick(order.instrument_token)
            if order.order_type is PaperOrderType.SL:
                processed.append(self._process_sl(order, tick))
            else:
                processed.append(self._apply_fill(order, self.fill_engine.simulate(order, tick)))
        return processed

    def simulate_fill_check(self, request: PaperFillCheckRequest) -> PaperFillResult:
        order = self._new_order(request.order, session_id="SIMULATION_ONLY")
        tick = request.tick or self._latest_tick(order.instrument_token)
        return self.fill_engine.simulate(order, tick)

    def summary(self) -> PaperSessionSummary:
        gross_pnl = sum(trade.gross_pnl for trade in self.trades)
        net_pnl = sum(trade.net_pnl for trade in self.trades)
        peak = self.account.initial_balance
        max_drawdown = 0.0
        for trade in self.trades:
            if trade.balance_after is None:
                continue
            peak = max(peak, trade.balance_after)
            max_drawdown = max(max_drawdown, peak - trade.balance_after)
        return PaperSessionSummary(
            paper_account_session_id=self.account.paper_account_session_id,
            initial_balance=self.account.initial_balance,
            current_balance=self.account.current_balance,
            realized_pnl=self.account.realized_pnl,
            unrealized_pnl=self.account.unrealized_pnl,
            total_charges=self.account.total_charges,
            order_count=len(self.orders),
            trade_count=len(self.trades),
            rejected_order_count=sum(
                order.status is PaperOrderStatus.PAPER_ORDER_REJECTED for order in self.orders
            ),
            cancelled_order_count=sum(
                order.status is PaperOrderStatus.PAPER_ORDER_CANCELLED for order in self.orders
            ),
            sl_limit_miss_count=sum(
                order.status is PaperOrderStatus.PAPER_SL_LIMIT_MISSED for order in self.orders
            ),
            ltp_fallback_fill_count=sum(
                order.fill_source is FillSource.LTP_FALLBACK for order in self.orders
            ),
            gross_pnl=round(gross_pnl, 2),
            net_pnl=round(net_pnl, 2),
            max_drawdown=round(max_drawdown, 2),
            charges_to_gross_profit_ratio=(
                round(self.account.total_charges / gross_pnl, 4) if gross_pnl > 0 else None
            ),
        )

    def readiness(self) -> PaperRealReadiness:
        score = 100 - self._stress_penalty
        reasons: list[str] = []
        rejected = sum(
            order.status is PaperOrderStatus.PAPER_ORDER_REJECTED for order in self.orders
        )
        sl_misses = sum(
            order.status is PaperOrderStatus.PAPER_SL_LIMIT_MISSED for order in self.orders
        )
        fallbacks = sum(order.fill_source is FillSource.LTP_FALLBACK for order in self.orders)
        optimistic = sum(order.fill_model is PaperFillModel.OPTIMISTIC for order in self.orders)
        score -= min(25, rejected * 3)
        score -= min(40, sl_misses * 20)
        score -= min(30, fallbacks * 10)
        score -= min(30, optimistic * 15)
        active_trade = self.active_trade()
        if active_trade and not active_trade.protective_sl_order_id:
            score -= 50
            reasons.append("An active paper trade is unprotected.")
        if rejected:
            reasons.append(f"{rejected} paper order rejection(s).")
        if sl_misses:
            reasons.append(f"{sl_misses} SL-limit miss event(s).")
        if fallbacks:
            reasons.append(f"{fallbacks} LTP fallback fill(s).")
        closed = sum(trade.state is PaperTradeState.TRADE_CLOSED for trade in self.trades)
        if self.closed_session_count < self.settings.minimum_paper_sessions_for_real_warning:
            reasons.append("Paper-session sample size is below the configured warning threshold.")
        score = max(0, min(100, score))
        status = (
            RealReadinessStatus.READY
            if score >= 85
            else RealReadinessStatus.CAUTION
            if score >= 65
            else RealReadinessStatus.NOT_READY
        )
        return PaperRealReadiness(
            status=status,
            score=score,
            reasons=reasons,
            recommendation=(
                "Paper mechanics are clean; continue building a larger sample."
                if status is RealReadinessStatus.READY
                else "Continue paper trading and resolve the listed realism/safety issues."
            ),
            sessions_completed=self.closed_session_count,
            trades_closed=closed,
        )

    def export(self, request: PaperExportRequest) -> PaperExportResult:
        summary = self.summary().model_dump(mode="json")
        summary["real_readiness"] = self.readiness().model_dump(mode="json")
        summary["settings"] = self.session.locked_settings_snapshot if self.session else {}
        result = self.exporter.export(
            request,
            summary=summary,
            orders=[item.model_dump(mode="json") for item in self.orders],
            trades=[item.model_dump(mode="json") for item in self.trades],
            ledger=[item.model_dump(mode="json") for item in self.ledger],
            audit=[item.model_dump(mode="json") for item in self.audit.list_recent_events(100)],
        )
        self._ledger(
            PaperLedgerEventType.EXPORT_COMPLETED
            if result.success
            else PaperLedgerEventType.EXPORT_FAILED,
            notes="Paper report export completed." if result.success else "Paper export failed.",
        )
        return result

    def run_stress_test(self, request: PaperStressTestRequest) -> PaperStressTestResult:
        known = {
            "spread_widening": ("Safety gate should reject non-marketable limits.", 5),
            "latency_spike": ("Simulated timestamps absorb latency without sleeping.", 5),
            "websocket_disconnect": ("Missing canonical tick blocks fills.", 10),
            "stale_tick": ("Stale data blocks entry.", 15),
            "partial_fill": ("Depth quantity caps the paper fill.", 5),
            "sl_limit_miss": ("SL recovery mode is required.", 20),
            "order_rejection": ("Rejected order remains auditable.", 5),
            "modification_rejection": ("Ten-modification hard stop remains active.", 5),
            "cancel_delay": ("Cancellation latency is metadata only.", 5),
        }
        key = request.scenario_name.strip().lower()
        description, base_impact = known.get(
            key, ("Unknown scenario safely produced no broker-side effect.", 1)
        )
        impact = min(40, base_impact * request.severity)
        self._stress_penalty = max(self._stress_penalty, impact)
        return PaperStressTestResult(
            stress_scenario_id=f"STRESS_{uuid4().hex[:10]}",
            scenario_name=request.scenario_name,
            result=description,
            failures_detected=[] if key in known else ["UNKNOWN_SCENARIO"],
            safety_blocks_triggered=["REAL_BROKER_CALLS_DISABLED"],
            readiness_score_impact=-impact,
        )

    def start_replay(self) -> dict[str, object]:
        if not self.settings.paper_replay_mode_enabled:
            raise ValueError("Paper replay mode is disabled.")
        status = self.market_data.manager.start_replay()
        return {"mode": "PAPER_REPLAY", "market_data": status.model_dump(mode="json")}

    def stop_replay(self) -> dict[str, object]:
        status = self.market_data.manager.stop_replay()
        return {"mode": "PAPER_REPLAY", "market_data": status.model_dump(mode="json")}

    def active_trade(self) -> PaperTrade | None:
        for trade in reversed(self.trades):
            if trade.state not in {PaperTradeState.TRADE_CLOSED, PaperTradeState.ERROR_LOCKED}:
                return trade
        return None

    def _validate(self, order: PaperOrder) -> tuple[str, str] | None:
        if self.session is None or self.session.status is not PaperSessionStatus.ACTIVE:
            return "PAPER_SESSION_NOT_ACTIVE", "Reset the virtual balance to start a session."
        if self.account.status is not PaperAccountStatus.ACTIVE:
            return "PAPER_ACCOUNT_NOT_ACTIVE", "Paper account is not active."
        instrument = self._instrument(order.instrument_token)
        if instrument is None:
            return "INSTRUMENT_MISSING", "Instrument token is absent from Module 7 master."
        if instrument.tradingsymbol.upper() != order.tradingsymbol.upper():
            return "INSTRUMENT_MISMATCH", "Token and exchange:tradingsymbol do not match."
        if instrument.exchange != order.exchange or order.exchange != "NFO":
            return "EXCHANGE_MISMATCH", "Phase 5 paper options require explicit NFO contract."
        if instrument.instrument_type not in {"CE", "PE"}:
            return "INVALID_INSTRUMENT_TYPE", "Only explicit CE/PE option contracts are accepted."
        if (
            order.side != instrument.instrument_type
            or order.instrument_type != instrument.instrument_type
        ):
            return "SELECTED_SIDE_MISMATCH", "Selected CE/PE side does not match instrument master."
        if instrument.is_expired or (instrument.expiry and instrument.expiry < date.today()):
            return "CONTRACT_EXPIRED", "Expired option contracts cannot be paper traded."
        if not instrument.lot_size or order.quantity % instrument.lot_size:
            return "INVALID_LOT_QUANTITY", "Quantity must be a whole instrument lot multiple."
        if not instrument.tick_size or not self._tick_aligned(order.price, instrument.tick_size):
            return "INVALID_TICK_SIZE", "Order price is not aligned to instrument tick size."
        if order.trigger_price and not self._tick_aligned(
            order.trigger_price, instrument.tick_size
        ):
            return "INVALID_TRIGGER_TICK", "Trigger price is not tick-size aligned."
        if order.order_type is PaperOrderType.SL:
            if order.transaction_type is not TransactionType.SELL:
                return "INVALID_SL_SIDE", "Phase 5 protective SL must be SELL."
            if order.trigger_price is None or order.price > order.trigger_price:
                return "INVALID_SL_RELATIONSHIP", "SELL SL limit must not exceed trigger."
        if order.order_role is PaperOrderRole.ENTRY:
            if order.transaction_type is not TransactionType.BUY:
                return "INVALID_ENTRY_SIDE", "Paper option entry must be BUY LIMIT."
            if order.order_type is not PaperOrderType.LIMIT:
                return "INVALID_ENTRY_TYPE", "Paper option entry must use LIMIT."
            if self.active_trade() is not None:
                return "ACTIVE_TRADE_EXISTS", "Only one active paper trade is allowed."
            if any(
                candidate.order_role is PaperOrderRole.ENTRY
                and candidate.status not in _CLOSED_ORDER_STATES
                for candidate in self.orders
                if candidate.paper_order_id != order.paper_order_id
            ):
                return "DUPLICATE_ENTRY", "A pending paper entry already exists."
            if not self.settings.allow_paper_trade_without_protective_sl and (
                order.protective_sl_trigger_price is None or order.protective_sl_limit_price is None
            ):
                return (
                    "PROTECTIVE_SL_REQUIRED",
                    "Entry requires trigger and limit for protective SL.",
                )
            if order.price * order.quantity > self.account.available_balance:
                return (
                    "INSUFFICIENT_PAPER_BALANCE",
                    f"Required premium exceeds available paper balance "
                    f"{self.account.available_balance:.2f}.",
                )
        else:
            trade = self.active_trade()
            if order.order_role is not PaperOrderRole.PROTECTIVE_SL and trade is None:
                return "NO_ACTIVE_TRADE", "A paper exit requires an active trade."
            if trade and order.quantity > trade.open_quantity:
                return "EXIT_QUANTITY_EXCEEDED", "Exit quantity exceeds open paper quantity."
        tick = self._latest_tick(order.instrument_token)
        if order.order_role is PaperOrderRole.ENTRY:
            if tick is None:
                return "MARKET_DATA_UNAVAILABLE", "No canonical tick is available."
            stale = tick.freshness_status in {
                FreshnessStatus.LIVE_STALE_UNEXPECTED,
                FreshnessStatus.DATA_UNSAFE,
                FreshnessStatus.WEBSOCKET_DISCONNECTED,
                FreshnessStatus.EXCHANGE_TIMESTAMP_INVALID,
            }
            if stale and not self.settings.allow_paper_trade_with_stale_data:
                return "STALE_MARKET_DATA", "Stale or unsafe market data blocks paper entry."
            if tick.quality_score < self.settings.block_new_entries_on_critical_quality_below:
                return "MARKET_DATA_QUALITY_LOW", "Critical market-data quality blocks entry."
            if not tick.depth and not self.settings.allow_paper_trade_without_depth:
                return "MARKET_DEPTH_UNAVAILABLE", "Depth is required by paper settings."
        return None

    def _new_order(
        self, request: PaperOrderRequest, *, session_id: str | None = None
    ) -> PaperOrder:
        latest_tick = self._latest_tick(request.instrument_token)
        return PaperOrder(
            paper_order_id=f"PAPER_ORD_{uuid4().hex[:12]}",
            paper_account_session_id=session_id
            or self.account.paper_account_session_id
            or "NO_SESSION",
            order_role=request.order_role,
            tradingsymbol=request.tradingsymbol,
            instrument_token=request.instrument_token,
            exchange=request.exchange,
            segment=request.segment,
            instrument_type=request.instrument_type,
            side=request.side,
            transaction_type=request.transaction_type,
            order_type=request.order_type,
            product=request.product,
            variety=request.variety,
            validity=request.validity,
            quantity=request.quantity,
            price=request.price,
            trigger_price=request.trigger_price,
            status=PaperOrderStatus.PAPER_ORDER_REQUESTED,
            pending_quantity=request.quantity,
            fill_model=request.fill_model or PaperFillModel(self.settings.paper_fill_model),
            latency_simulated=self.settings.paper_latency_simulation_enabled,
            data_quality_at_order=latest_tick.quality_score if latest_tick else 0,
            source_mode="PAPER",
            tag=request.tag,
            notes=request.notes,
            protective_sl_trigger_price=request.protective_sl_trigger_price,
            protective_sl_limit_price=request.protective_sl_limit_price,
        )

    def _apply_fill(self, order: PaperOrder, result: PaperFillResult) -> PaperOrder:
        if not result.filled:
            return order
        total_filled = order.filled_quantity + result.filled_quantity
        average = (
            order.average_price * order.filled_quantity
            + result.average_price * result.filled_quantity
        ) / total_filled
        status = (
            PaperOrderStatus.PAPER_ORDER_PARTIALLY_FILLED
            if result.remaining_quantity
            else PaperOrderStatus.PAPER_ORDER_FILLED
        )
        if order.order_role is not PaperOrderRole.ENTRY:
            status = (
                PaperOrderStatus.PAPER_EXIT_OPEN
                if result.remaining_quantity
                else PaperOrderStatus.PAPER_EXIT_FILLED
            )
        filled = order.model_copy(
            update={
                "status": status,
                "filled_quantity": total_filled,
                "pending_quantity": result.remaining_quantity,
                "average_price": round(average, 4),
                "filled_time": utc_now() if not result.remaining_quantity else None,
                "updated_time": utc_now(),
                "fill_source": result.fill_source,
                "real_fill_confidence": result.confidence,
                "slippage_ticks": result.slippage_ticks,
                "slippage_amount": result.slippage_amount,
                "slippage_reason": result.reason,
                "simulated_latency_ms": result.simulated_latency_ms,
                "data_quality_at_order": result.data_quality_at_fill,
            }
        )
        self._replace_order(filled)
        if order.order_role is PaperOrderRole.ENTRY:
            self._on_entry_fill(filled, result.filled_quantity)
        elif order.order_role is not PaperOrderRole.PROTECTIVE_SL:
            self._on_exit_fill(filled)
        return filled

    def _on_entry_fill(self, order: PaperOrder, newly_filled: int) -> None:
        instrument = self._instrument(order.instrument_token)
        if instrument is None or instrument.lot_size is None:
            raise RuntimeError("Validated instrument metadata disappeared.")
        event = (
            PaperLedgerEventType.ENTRY_PARTIAL_FILL
            if order.pending_quantity
            else PaperLedgerEventType.ENTRY_FILLED
        )
        self._ledger(event, order_id=order.paper_order_id, notes="PAPER entry fill recorded.")
        trade = self.active_trade()
        if trade is None:
            trade = PaperTrade(
                trade_id=f"PAPER_TRD_{uuid4().hex[:12]}",
                paper_account_session_id=order.paper_account_session_id,
                state=PaperTradeState.ENTRY_FILLED,
                tradingsymbol=order.tradingsymbol,
                instrument_token=order.instrument_token,
                side=order.side,
                lot_size=instrument.lot_size,
                quantity=order.filled_quantity,
                open_quantity=order.filled_quantity,
                entry_order_id=order.paper_order_id,
                entry_time=order.created_time,
                entry_average_price=order.average_price,
                initial_sl_trigger=order.protective_sl_trigger_price or 0,
                initial_sl_limit=order.protective_sl_limit_price or 0,
                balance_before=self.account.current_balance,
                fill_model=order.fill_model,
                real_fill_confidence=order.real_fill_confidence,
            )
            self.trades.append(trade)
        else:
            new_total = trade.quantity + newly_filled
            weighted = (
                trade.entry_average_price * trade.quantity + order.average_price * newly_filled
            ) / new_total
            trade = trade.model_copy(
                update={
                    "quantity": new_total,
                    "open_quantity": trade.open_quantity + newly_filled,
                    "entry_average_price": round(weighted, 4),
                }
            )
            self._replace_trade(trade)
        self.account = self.account.model_copy(update={"active_trade_id": trade.trade_id})
        self._ensure_protective_sl(trade, order)

    def _ensure_protective_sl(self, trade: PaperTrade, entry: PaperOrder) -> None:
        trigger = entry.protective_sl_trigger_price
        limit = entry.protective_sl_limit_price
        if trigger is None or limit is None:
            self._replace_trade(trade.model_copy(update={"state": PaperTradeState.ERROR_LOCKED}))
            self.account = self.account.model_copy(
                update={"status": PaperAccountStatus.ERROR_LOCKED}
            )
            return
        existing = (
            self._find_order(trade.protective_sl_order_id) if trade.protective_sl_order_id else None
        )
        if existing:
            protected = existing.model_copy(
                update={
                    "quantity": trade.open_quantity,
                    "pending_quantity": trade.open_quantity,
                    "updated_time": utc_now(),
                }
            )
            self._replace_order(protected)
            return
        sl = PaperOrder(
            paper_order_id=f"PAPER_ORD_{uuid4().hex[:12]}",
            paper_account_session_id=trade.paper_account_session_id,
            trade_id=trade.trade_id,
            order_role=PaperOrderRole.PROTECTIVE_SL,
            tradingsymbol=trade.tradingsymbol,
            instrument_token=trade.instrument_token,
            exchange="NFO",
            segment="NFO-OPT",
            instrument_type=trade.side,
            side=trade.side,
            transaction_type=TransactionType.SELL,
            order_type=PaperOrderType.SL,
            product="NRML",
            variety="regular",
            validity="DAY",
            quantity=trade.open_quantity,
            price=limit,
            trigger_price=trigger,
            status=PaperOrderStatus.PAPER_SL_TRIGGER_PENDING,
            pending_quantity=trade.open_quantity,
            fill_model=entry.fill_model,
            data_quality_at_order=entry.data_quality_at_order,
            source_mode="PAPER",
            tag="PAPER_SL",
        )
        self.orders.append(sl)
        protected_trade = trade.model_copy(
            update={
                "state": PaperTradeState.TRADE_PROTECTED,
                "protective_sl_order_id": sl.paper_order_id,
            }
        )
        self._replace_trade(protected_trade)
        self._ledger(
            PaperLedgerEventType.PROTECTIVE_SL_PLACED,
            trade_id=trade.trade_id,
            order_id=sl.paper_order_id,
            notes="Protective PAPER SELL SL created for filled quantity.",
        )

    def _process_sl(self, order: PaperOrder, tick: CanonicalTick | None) -> PaperOrder:
        if tick is None or tick.last_price is None or order.trigger_price is None:
            return order
        if order.status is PaperOrderStatus.PAPER_SL_TRIGGER_PENDING:
            if tick.last_price > order.trigger_price:
                return order
            triggered = order.model_copy(
                update={
                    "status": PaperOrderStatus.PAPER_SL_TRIGGERED,
                    "updated_time": utc_now(),
                }
            )
            self._replace_order(triggered)
            self._ledger(
                PaperLedgerEventType.SL_TRIGGERED,
                trade_id=order.trade_id,
                order_id=order.paper_order_id,
                notes="PAPER SL trigger crossed; sell limit activation recorded.",
            )
            return triggered
        triggered = order.model_copy(
            update={
                "status": PaperOrderStatus.PAPER_SL_LIMIT_OPEN,
                "updated_time": utc_now(),
            }
        )
        self._replace_order(triggered)
        if order.status is PaperOrderStatus.PAPER_SL_TRIGGERED:
            self._ledger(
                PaperLedgerEventType.SL_LIMIT_OPEN,
                trade_id=order.trade_id,
                order_id=order.paper_order_id,
                notes="Triggered PAPER SELL limit is open.",
            )
        result = self.fill_engine.simulate(triggered, tick)
        if result.filled:
            filled = triggered.model_copy(
                update={
                    "status": PaperOrderStatus.PAPER_SL_LIMIT_FILLED,
                    "filled_quantity": result.filled_quantity,
                    "pending_quantity": result.remaining_quantity,
                    "average_price": result.average_price,
                    "fill_source": result.fill_source,
                    "real_fill_confidence": result.confidence,
                    "filled_time": utc_now(),
                    "updated_time": utc_now(),
                    "slippage_ticks": result.slippage_ticks,
                    "slippage_amount": result.slippage_amount,
                }
            )
            self._replace_order(filled)
            self._ledger(
                PaperLedgerEventType.SL_LIMIT_FILLED,
                trade_id=order.trade_id,
                order_id=order.paper_order_id,
                notes="Triggered PAPER SL limit filled.",
            )
            self._close_trade_from_sl(filled)
            return filled
        if tick.last_price < order.price and self.settings.paper_sl_limit_miss_simulation_enabled:
            missed = triggered.model_copy(
                update={
                    "status": PaperOrderStatus.PAPER_SL_LIMIT_MISSED,
                    "updated_time": utc_now(),
                    "notes": "Price moved below SL limit before simulated fill.",
                }
            )
            self._replace_order(missed)
            trade = self.active_trade()
            if trade:
                self._replace_trade(
                    trade.model_copy(
                        update={
                            "state": PaperTradeState.SL_RECOVERY_MODE,
                            "sl_limit_missed": True,
                        }
                    )
                )
            self._ledger(
                PaperLedgerEventType.SL_LIMIT_MISSED,
                trade_id=order.trade_id,
                order_id=order.paper_order_id,
                notes="PAPER SL-limit missed; recovery mode entered.",
            )
            self._ledger(
                PaperLedgerEventType.SL_RECOVERY_STARTED,
                trade_id=order.trade_id,
                order_id=order.paper_order_id,
                notes="Aggressive PAPER sell-limit recovery requires explicit handling.",
            )
            return missed
        return triggered

    def _on_exit_fill(self, order: PaperOrder) -> None:
        trade = self.active_trade()
        if trade is None:
            return
        if order.filled_quantity < trade.open_quantity:
            self._replace_trade(
                trade.model_copy(
                    update={
                        "state": PaperTradeState.EXIT_ORDER_OPEN,
                        "open_quantity": trade.open_quantity - order.filled_quantity,
                    }
                )
            )
            return
        self._close_trade(trade, order.average_price, order.paper_order_id)

    def _close_trade_from_sl(self, order: PaperOrder) -> None:
        trade = self.active_trade()
        if trade:
            self._close_trade(trade, order.average_price, order.paper_order_id)

    def _close_trade(self, trade: PaperTrade, exit_price: float, exit_order_id: str) -> None:
        gross = (exit_price - trade.entry_average_price) * trade.open_quantity
        charges = (
            self.charges_engine.calculate(
                buy_price=trade.entry_average_price,
                sell_price=exit_price,
                quantity=trade.open_quantity,
            )
            if self.settings.paper_charges_enabled
            else None
        )
        total_charges = charges.total_charges if charges else 0
        net = gross - total_charges
        new_balance = self.account.current_balance + net
        closed = trade.model_copy(
            update={
                "state": PaperTradeState.TRADE_CLOSED,
                "open_quantity": 0,
                "exit_order_id": exit_order_id,
                "exit_time": utc_now(),
                "exit_average_price": exit_price,
                "gross_pnl": round(gross, 2),
                "charges": total_charges,
                "net_pnl": round(net, 2),
                "balance_after": round(new_balance, 2),
            }
        )
        self._replace_trade(closed)
        self.account = self.account.model_copy(
            update={
                "current_balance": round(new_balance, 2),
                "available_balance": round(new_balance, 2),
                "blocked_premium": 0,
                "realized_pnl": round(self.account.realized_pnl + net, 2),
                "total_charges": round(self.account.total_charges + total_charges, 2),
                "active_trade_id": None,
                "updated_at": utc_now(),
            }
        )
        for candidate in list(self.orders):
            if (
                candidate.trade_id == trade.trade_id
                and candidate.paper_order_id != exit_order_id
                and candidate.status not in _CLOSED_ORDER_STATES
            ):
                self._replace_order(
                    candidate.model_copy(
                        update={
                            "status": PaperOrderStatus.PAPER_ORDER_CANCELLED,
                            "cancelled_quantity": candidate.pending_quantity,
                            "pending_quantity": 0,
                            "cancelled_time": utc_now(),
                        }
                    )
                )
        self._ledger(
            PaperLedgerEventType.CHARGES_DEDUCTED,
            trade_id=trade.trade_id,
            order_id=exit_order_id,
            notes="Estimated PAPER charges deducted.",
            charges=total_charges,
        )
        self._ledger(
            PaperLedgerEventType.PNL_POSTED,
            trade_id=trade.trade_id,
            order_id=exit_order_id,
            notes="Net PAPER P&L posted.",
            gross_pnl=gross,
            charges=total_charges,
            net_pnl=net,
        )
        if self.settings.paper_auto_save_after_each_trade:
            self._safe_auto_export()

    def _reject(self, order: PaperOrder, category: str, reason: str) -> PaperOrder:
        rejected = order.model_copy(
            update={
                "status": PaperOrderStatus.PAPER_ORDER_REJECTED,
                "rejection_category": category,
                "rejection_reason": reason,
                "pending_quantity": 0,
                "updated_time": utc_now(),
            }
        )
        self._replace_order(rejected)
        if self.session:
            self._ledger(
                PaperLedgerEventType.ORDER_REJECTED,
                order_id=order.paper_order_id,
                notes=reason,
                details={"category": category},
            )
        self._audit("PAPER_ORDER_REJECTED", reason, {"category": category})
        return rejected

    def _ledger(
        self,
        event_type: PaperLedgerEventType,
        *,
        trade_id: str | None = None,
        order_id: str | None = None,
        notes: str,
        details: dict[str, object] | None = None,
        gross_pnl: float = 0,
        charges: float = 0,
        net_pnl: float = 0,
    ) -> None:
        if not self.account.paper_account_session_id:
            return
        entry = PaperLedgerEntry(
            ledger_id=f"LEDGER_{uuid4().hex[:12]}",
            paper_account_session_id=self.account.paper_account_session_id,
            event_type=event_type,
            trade_id=trade_id,
            paper_order_id=order_id,
            opening_balance=self.account.initial_balance,
            available_balance_before=self.account.available_balance,
            available_balance_after=self.account.available_balance,
            blocked_premium_before=self.account.blocked_premium,
            blocked_premium_after=self.account.blocked_premium,
            realized_pnl=self.account.realized_pnl,
            unrealized_pnl=self.account.unrealized_pnl,
            gross_pnl=round(gross_pnl, 2),
            charges=round(charges, 2),
            net_pnl=round(net_pnl, 2),
            closing_balance=self.account.current_balance,
            notes=notes,
            safe_details=details or {},
        )
        self.ledger.append(entry)

    def _close_session_internal(self) -> PaperSession:
        if self.session is None:
            raise ValueError("No paper session exists.")
        self.session = self.session.model_copy(
            update={
                "status": PaperSessionStatus.CLOSED,
                "session_end_time": utc_now(),
                "closing_balance": self.account.current_balance,
            }
        )
        self.closed_session_count += 1
        self._ledger(PaperLedgerEventType.SESSION_CLOSED, notes="PAPER session closed.")
        if self.settings.paper_auto_save_at_session_end:
            self._safe_auto_export()
        self.account = self.account.model_copy(update={"status": PaperAccountStatus.INACTIVE})
        return self.session

    def _safe_auto_export(self) -> None:
        try:
            self.export(
                PaperExportRequest(
                    include_csv=self.settings.paper_save_csv_enabled,
                    include_excel=self.settings.paper_save_excel_enabled,
                    include_json_audit=self.settings.paper_save_json_audit_enabled,
                )
            )
        except (OSError, ValueError):
            self._ledger(
                PaperLedgerEventType.EXPORT_FAILED,
                notes="Automatic PAPER report export failed.",
            )

    def _has_unresolved_orders(self) -> bool:
        return any(order.status not in _CLOSED_ORDER_STATES for order in self.orders)

    def _instrument(self, token: int) -> CanonicalInstrument | None:
        return self.connection.manager.lookup_instrument_by_token(token)

    def _latest_tick(self, token: int) -> CanonicalTick | None:
        return self.market_data.manager.latest_ticks.get_latest_tick(token)

    def _find_order(self, order_id: str | None) -> PaperOrder:
        for order in self.orders:
            if order.paper_order_id == order_id:
                return order
        raise ValueError("Unknown paper order ID.")

    def _replace_order(self, replacement: PaperOrder) -> None:
        for index, order in enumerate(self.orders):
            if order.paper_order_id == replacement.paper_order_id:
                self.orders[index] = replacement
                return
        self.orders.append(replacement)

    def _replace_trade(self, replacement: PaperTrade) -> None:
        for index, trade in enumerate(self.trades):
            if trade.trade_id == replacement.trade_id:
                self.trades[index] = replacement
                return
        self.trades.append(replacement)

    def _set_blocked_premium(self, blocked: float) -> None:
        blocked = round(max(0, blocked), 2)
        self.account = self.account.model_copy(
            update={
                "blocked_premium": blocked,
                "available_balance": round(self.account.current_balance - blocked, 2),
                "updated_at": utc_now(),
            }
        )

    def _latency(self, action: str) -> int:
        if not self.settings.paper_latency_simulation_enabled:
            return 0
        ranges = {
            "modify": (
                self.settings.paper_modify_delay_ms_min,
                self.settings.paper_modify_delay_ms_max,
            ),
            "cancel": (
                self.settings.paper_cancel_delay_ms_min,
                self.settings.paper_cancel_delay_ms_max,
            ),
        }
        low, high = ranges[action]
        return (low + high) // 2

    @staticmethod
    def _tick_aligned(price: float, tick_size: float) -> bool:
        units = price / tick_size
        return abs(units - round(units)) < 1e-7

    def _audit(self, event_type: str, message: str, details: dict[str, object]) -> None:
        self.audit.record_event(
            module="paper_broker",
            event_type=event_type,
            message=message,
            severity=SafetyLevel.INFO,
            details=details,
        )
