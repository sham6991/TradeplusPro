"""Phase 7 Market Behaviour permission and explainability facade."""

from app.settings import Settings
from backend.contracts.backtesting import HistoricalDecisionContext
from backend.contracts.market_behaviour import (
    MarketBehaviourDecision,
    MarketBehaviourStatus,
)
from backend.contracts.market_context import (
    MarketBehaviourSampleRequest,
    MarketContextSnapshot,
)
from backend.contracts.market_reasoning import MarketReasoningSnapshot
from backend.core.audit import AuditService
from backend.core.enums import SafetyLevel
from backend.modules.connection.service import ConnectionService
from backend.modules.market_behaviour.context import MarketContextBuilder
from backend.modules.market_behaviour.decision import MarketDecisionEngine
from backend.modules.market_data.service import MarketDataService
from backend.modules.schema.service import SchemaService


class MarketBehaviourService:
    def __init__(
        self,
        settings: Settings,
        market_data_service: MarketDataService,
        schema_service: SchemaService,
        connection_service: ConnectionService,
        audit_service: AuditService,
    ) -> None:
        self.settings = settings
        self.market_data = market_data_service
        self.schema = schema_service
        self.connection = connection_service
        self.audit = audit_service
        self.context_builder = MarketContextBuilder(
            settings, market_data_service, connection_service
        )
        self.engine = MarketDecisionEngine(settings)
        self.latest_context = MarketContextSnapshot(source_mode="DISABLED")
        self.latest_decision = MarketBehaviourDecision()
        self.latest_reasoning = self._initial_reasoning()
        self.latest_filters: dict[str, object] = {}

    def get_status(self) -> MarketBehaviourStatus:
        return MarketBehaviourStatus(
            latest_permission=self.latest_decision.trade_permission,
            data_ready=bool(self.latest_context.futures_1m_candles),
            warnings=[
                "Market Behaviour outputs permission only.",
                "Trade Strategy remains Phase 8 work.",
                "No order actions exist in Module 1.",
            ],
        )

    def get_current_decision(self) -> MarketBehaviourDecision:
        return self.latest_decision

    def get_latest_decision(self) -> MarketBehaviourDecision:
        return self.latest_decision

    def get_latest_reasoning(self) -> MarketReasoningSnapshot:
        return self.latest_reasoning

    def get_latest_context(self) -> MarketContextSnapshot:
        return self.latest_context

    def evaluate_current(self) -> MarketBehaviourDecision:
        return self.evaluate_from_context(self.context_builder.from_current())

    def evaluate_sample(self, request: MarketBehaviourSampleRequest) -> MarketBehaviourDecision:
        if self.settings.environment not in {"development", "test"}:
            raise ValueError("Sample evaluation is available only in development/tests.")
        return self.evaluate_from_context(self.context_builder.from_sample(request))

    def evaluate_historical(
        self, historical_context: HistoricalDecisionContext
    ) -> MarketBehaviourDecision:
        return self.evaluate_from_context(self.context_builder.from_historical(historical_context))

    def evaluate_from_context(self, context: MarketContextSnapshot) -> MarketBehaviourDecision:
        decision, reasoning, filters = self.engine.evaluate(context)
        self.latest_context = context
        self.latest_decision = decision
        self.latest_reasoning = reasoning
        self.latest_filters = filters
        self.audit.record_event(
            module="market_behaviour",
            event_type="MARKET_PERMISSION_EVALUATED",
            message="Market permission evaluated without any order action.",
            severity=SafetyLevel.INFO,
            details={
                "decision_id": decision.decision_id,
                "source_mode": decision.source_mode,
                "permission": decision.trade_permission.value,
                "preferred_side": decision.preferred_side.value,
                "confidence": decision.final_confidence_score,
            },
        )
        return decision

    def list_playbooks(self) -> list[dict[str, str]]:
        return [
            {
                "playbook": name,
                "description": description,
                "module_boundary": "Permission only; Module 2 must create any trade plan.",
            }
            for name, description in {
                "OR_BREAKOUT_CONTINUATION": "Confirmed OR high break and aligned CE context.",
                "OR_BREAKDOWN_CONTINUATION": "Confirmed OR low break and aligned PE context.",
                "TREND_PULLBACK_CE": "Uptrend watch awaiting controlled pullback.",
                "TREND_PULLBACK_PE": "Downtrend watch awaiting controlled pullback.",
                "COMPRESSION_BREAKOUT": "Compression awaiting upside expansion.",
                "COMPRESSION_BREAKDOWN": "Compression awaiting downside expansion.",
                "NO_TRADE_CHOP": "Erratic overlapping price action.",
                "NO_TRADE_TRAP": "Failed level break/trap risk.",
                "NO_TRADE_EVENT": "Event risk overrides direction.",
                "NO_TRADE_DATA_UNSAFE": "Canonical market data is unsafe.",
            }.items()
        ]

    def get_current_regime(self) -> dict[str, object]:
        return {
            "market_regime": self.latest_decision.market_regime,
            "market_sub_regime": self.latest_decision.market_sub_regime,
            "trend_structure": self.latest_decision.trend_structure_context,
            "volatility": self.latest_decision.volatility_context,
        }

    def get_current_bias(self) -> dict[str, object]:
        return {
            "bias_direction": self.latest_decision.bias_direction,
            "bias_strength": self.latest_decision.bias_strength,
            "bias_locked": self.latest_decision.bias_locked,
            "bias_lock_reason": self.latest_decision.bias_lock_reason,
            "bias_decay_status": self.latest_decision.bias_decay_status,
        }

    def get_active_filters(self) -> dict[str, object]:
        return dict(self.latest_filters)

    @staticmethod
    def _initial_reasoning() -> MarketReasoningSnapshot:
        decision = MarketBehaviourDecision()
        return MarketReasoningSnapshot(
            decision_id=decision.decision_id,
            headline="NO_TRADE: market context not evaluated",
            permission=decision.trade_permission,
            preferred_side=decision.preferred_side,
            confidence=0,
            block_reasons=["Market context has not been evaluated."],
            what_to_wait_for=["Fresh canonical Nifty futures candles."],
            plain_english_summary=decision.user_explanation,
            module_trace=["INITIAL_STATE"],
        )
