"""Phase 8 Trade Strategy facade; decisions only, never execution."""

from __future__ import annotations

from app.settings import Settings
from backend.contracts.backtesting import CanonicalTradeResult, HistoricalDecisionContext
from backend.contracts.market_behaviour import MarketBehaviourDecision
from backend.contracts.trade_strategy import (
    ActiveTradeSnapshot,
    EntryReadiness,
    ExitDecision,
    PostTradeReview,
    TradeManagementDecision,
    TradeQualityGrade,
    TradeStrategyContext,
    TradeStrategyDecision,
    TradeStrategyStatus,
)
from backend.core.audit import AuditService
from backend.core.enums import SafetyLevel
from backend.modules.connection.service import ConnectionService
from backend.modules.market_behaviour.service import MarketBehaviourService
from backend.modules.market_data.service import MarketDataService
from backend.modules.schema.service import SchemaService
from backend.modules.trade_strategy.backtest_adapter import BacktestTradeStrategyAdapter
from backend.modules.trade_strategy.context import TradeStrategyContextBuilder
from backend.modules.trade_strategy.entry import (
    EntryDecisionEngine,
    EntryTypeClassifier,
    ModeSuitabilityChecker,
    PremiumResponseEngine,
    SelectedContractStrategyValidator,
    StrategyRiskStateEngine,
    TradeQualityGrader,
    TradeZoneEngine,
)
from backend.modules.trade_strategy.management import ActiveTradeManager
from backend.modules.trade_strategy.planning import (
    InitialSLPlanner,
    Module3InstructionPlanner,
    PartialExitDecisionEngine,
    ReEntryEngine,
    TargetPlanner,
    TimeStopEngine,
)
from backend.modules.trade_strategy.post_trade_review import PostTradeReviewGenerator
from backend.modules.trade_strategy.thesis import TradeThesisBuilder, TradeThesisValidator


class TradeStrategyService:
    def __init__(
        self,
        settings: Settings,
        market_behaviour_service: MarketBehaviourService,
        market_data_service: MarketDataService,
        connection_service: ConnectionService,
        schema_service: SchemaService,
        audit_service: AuditService,
    ) -> None:
        self.settings = settings
        self.market_behaviour = market_behaviour_service
        self.market_data = market_data_service
        self.connection = connection_service
        self.schema = schema_service
        self.audit = audit_service
        self.context_builder = TradeStrategyContextBuilder(
            settings,
            market_behaviour_service,
            market_data_service,
            connection_service,
        )
        self.entry_types = EntryTypeClassifier()
        self.theses = TradeThesisBuilder()
        self.contracts = SelectedContractStrategyValidator(settings)
        self.zones = TradeZoneEngine(settings)
        self.premium = PremiumResponseEngine()
        self.modes = ModeSuitabilityChecker(settings)
        self.grades = TradeQualityGrader()
        self.risk_states = StrategyRiskStateEngine(settings)
        self.sl = InitialSLPlanner(settings)
        self.targets = TargetPlanner(settings)
        self.entry = EntryDecisionEngine(settings)
        self.instructions = Module3InstructionPlanner()
        self.time_stops = TimeStopEngine(settings)
        self.partial_exits = PartialExitDecisionEngine(settings)
        self.reentries = ReEntryEngine(settings)
        self.active_manager = ActiveTradeManager(settings)
        self.reviews = PostTradeReviewGenerator()
        self.latest_decision = TradeStrategyDecision()
        self.latest_management: TradeManagementDecision | None = None
        self.latest_review: PostTradeReview | None = None
        self.historical_outputs: list[TradeStrategyDecision] = []

    def get_status(self) -> TradeStrategyStatus:
        risk = self.latest_decision.strategy_risk_state.strategy_risk_state
        return TradeStrategyStatus(
            latest_readiness=self.latest_decision.entry_readiness,
            current_risk_state=risk,
            warnings=[
                "Module 2 plans entries/exits but cannot execute them.",
                "Real broker execution remains locked until Phase 9.",
                "Paper/backtest account mutation is outside this service.",
            ],
        )

    def get_current_decision(self) -> TradeStrategyDecision:
        return self.latest_decision

    def get_latest_decision(self) -> TradeStrategyDecision:
        return self.latest_decision

    def evaluate_current(self) -> TradeStrategyDecision:
        return self.evaluate_from_context(self.context_builder.from_current())

    def evaluate_historical(
        self,
        historical_context: HistoricalDecisionContext,
        market_decision: MarketBehaviourDecision,
    ) -> TradeStrategyDecision:
        context = self.context_builder.from_historical(historical_context, market_decision)
        decision = self.evaluate_from_context(BacktestTradeStrategyAdapter.adapt(context))
        self.historical_outputs.append(decision)
        return decision

    def evaluate_from_context(self, context: TradeStrategyContext) -> TradeStrategyDecision:
        entry_type, entry_reasons = self.entry_types.classify(context)
        thesis = self.theses.build(context, entry_type)
        thesis_valid, thesis_invalid = TradeThesisValidator.validate(thesis)
        contract = self.contracts.validate(context)
        zone = self.zones.evaluate(context, entry_type)
        premium = self.premium.evaluate_pre_entry(context)
        mode, mode_reasons = self.modes.evaluate(context, premium)
        grade, score, grade_reasons = self.grades.grade(context, mode, contract, zone, premium)
        risk_state = self.risk_states.evaluate(context)
        sl_plan, breathing = self.sl.build(context, entry_type)
        target_plan, rr_plan = self.targets.build(context, sl_plan)
        readiness, blocks, missing = self.entry.readiness(
            context,
            thesis,
            entry_type,
            mode,
            grade,
            contract,
            zone,
            premium,
            risk_state,
            sl_plan.sl_valid,
            rr_plan.acceptable,
        )
        urgency = self.entry.urgency(context, readiness, entry_type, premium, zone)
        instruction = self.instructions.entry(
            context,
            readiness,
            urgency,
            sl_plan,
            target_plan,
            blocks or entry_reasons,
        )
        time_stop = self.time_stops.plan(context.selected_mode)
        reentry = self.reentries.evaluate(context)
        partial = self.partial_exits.plan(context.selected_lots)
        grade_flags = self._grade_permissions(grade)
        allowed = readiness is EntryReadiness.READY and not blocks
        reason_summary = list(
            dict.fromkeys(blocks + entry_reasons + mode_reasons + grade_reasons + premium.reason)
        )
        decision = TradeStrategyDecision(
            source_mode=context.source_mode,
            market_decision_id=context.market_decision.decision_id,
            market_permission=context.market_decision.trade_permission.value,
            preferred_side=context.market_decision.preferred_side,
            selected_side=context.selected_side,
            side=context.selected_side,
            selected_mode=context.selected_mode,
            selected_contract=context.selected_contract,
            trade_allowed=allowed,
            trade_blocked=not allowed,
            block_reasons=blocks,
            warnings=context.market_decision.warnings,
            trade_thesis=thesis,
            thesis_valid=thesis_valid,
            thesis_invalid_reasons=thesis_invalid,
            entry_type=entry_type,
            entry_type_quality=grade,
            entry_type_reason=entry_reasons,
            entry_readiness=readiness,
            entry_urgency=urgency,
            entry_trigger=zone.trigger_price,
            entry_zone=zone,
            entry_price_plan=(
                context.selected_tick.best_ask
                if context.selected_tick and context.selected_tick.best_ask
                else context.selected_tick.last_price
                if context.selected_tick
                else None
            ),
            entry_timeout_plan=instruction.timeout_seconds,
            module3_entry_instruction=instruction,
            mode_suitability=mode,
            mode_suitability_reason=mode_reasons,
            trade_quality_grade=grade,
            trade_quality_score=score,
            grade_reason=grade_reasons,
            real_mode_allowed_by_grade=grade_flags[0],
            paper_mode_allowed_by_grade=grade_flags[1],
            backtest_mode_allowed_by_grade=grade_flags[2],
            contract_validation=contract,
            initial_sl_plan=sl_plan,
            sl_breathing_room_status=breathing,
            target_plan=target_plan,
            risk_reward_plan=rr_plan,
            max_risk_plan=(
                f"Estimated maximum premium risk {rr_plan.estimated_total_risk:.2f}; "
                "Module 3 must revalidate margin and live prices."
            ),
            lots_from_user=context.selected_lots,
            quantity_plan=contract.quantity,
            time_stop_plan=time_stop,
            premium_response_expectation=premium,
            partial_exit_plan=partial,
            reentry_plan=reentry,
            strategy_risk_state=risk_state,
            exit_decision=ExitDecision(),
            exit_hierarchy_snapshot=[
                "1 EMERGENCY_EXIT",
                "2 HARD_INVALIDATION_EXIT",
                "3 BROKER_PROTECTIVE_SL_HIT",
                "4 DATA_OR_ORDER_UNSAFE_EXIT",
                "5 PREMIUM_FAILURE_EXIT",
                "6 MARKET_BEHAVIOUR_REVERSAL_EXIT",
                "7 TIME_STOP_EXIT",
                "8 TARGET_REACHED_EXIT",
                "9 TRAILING_STOP_EXIT",
                "10 END_OF_DAY_SQUARE_OFF",
                "11 MANUAL_EXIT",
            ],
            module3_exit_instruction=ExitDecision().module3_instruction,
            reason_summary=reason_summary,
            user_explanation=self._explain(readiness, thesis.user_explanation, blocks),
            missing_confirmations=missing,
            confirmation_requirements=context.market_decision.confirmation_requirements,
            invalidation_conditions=thesis.invalidation_reason,
        )
        self.latest_decision = decision
        self.audit.record_event(
            module="trade_strategy",
            event_type="TRADE_STRATEGY_EVALUATED",
            message="Trade strategy evaluated without executing an order.",
            severity=SafetyLevel.INFO,
            details={
                "decision_id": decision.decision_id,
                "source_mode": decision.source_mode,
                "readiness": decision.entry_readiness.value,
                "grade": (
                    decision.trade_quality_grade.value
                    if isinstance(decision.trade_quality_grade, TradeQualityGrade)
                    else decision.trade_quality_grade
                ),
                "instruction": decision.module3_entry_instruction.instruction_type.value,
                "executed": False,
            },
        )
        return decision

    def manage_active_trade(self, snapshot: ActiveTradeSnapshot) -> TradeManagementDecision:
        result = self.active_manager.manage(snapshot)
        self.latest_management = result
        self.audit.record_event(
            module="trade_strategy",
            event_type="ACTIVE_TRADE_MANAGED",
            message="Active trade strategy evaluated without order execution.",
            severity=SafetyLevel.WARNING
            if result.exit_decision.exit_required
            else SafetyLevel.INFO,
            details={
                "management_id": result.management_id,
                "active_trade_id": result.active_trade_id,
                "exit_required": result.exit_decision.exit_required,
                "instruction": result.module3_instruction.instruction_type.value,
                "executed": False,
            },
        )
        return result

    def evaluate_exit(self, snapshot: ActiveTradeSnapshot) -> ExitDecision:
        return self.manage_active_trade(snapshot).exit_decision

    def update_mfe_mae(self, snapshot: ActiveTradeSnapshot) -> object:
        return self.manage_active_trade(snapshot).mfe_mae_snapshot

    def generate_post_trade_review(self, trade_result: CanonicalTradeResult) -> PostTradeReview:
        review = self.reviews.generate(trade_result)
        self.latest_review = review
        return review

    def build_trade_thesis(
        self,
        context: TradeStrategyContext,
        market_decision: MarketBehaviourDecision | None = None,
    ) -> object:
        if market_decision is not None:
            context = context.model_copy(update={"market_decision": market_decision})
        entry_type, _ = self.entry_types.classify(context)
        return self.theses.build(context, entry_type)

    @staticmethod
    def _grade_permissions(
        grade: TradeQualityGrade,
    ) -> tuple[bool, bool, bool]:
        real = grade in {TradeQualityGrade.A_PLUS, TradeQualityGrade.A}
        paper = grade in {
            TradeQualityGrade.A_PLUS,
            TradeQualityGrade.A,
            TradeQualityGrade.B,
        }
        return real, paper, paper

    @staticmethod
    def _explain(readiness: EntryReadiness, thesis_explanation: str, blocks: list[str]) -> str:
        if readiness is EntryReadiness.READY:
            return (
                thesis_explanation
                + " Module 3 receives a controlled instruction and must validate again."
            )
        if blocks:
            return "Entry blocked: " + "; ".join(blocks)
        return f"Entry state is {readiness.value}; continue watching required confirmations."
