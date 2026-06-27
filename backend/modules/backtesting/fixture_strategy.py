"""Deterministic fixture adapter, permanently labelled TEST_ONLY."""

from datetime import datetime

from backend.contracts.backtesting import (
    BacktestDataset,
    BacktestRunRequest,
    FixtureSignal,
    HistoricalDecisionContext,
    StrategyAdapterType,
)
from backend.contracts.market_behaviour import MarketBehaviourDecision
from backend.contracts.trade_strategy import EntryReadiness, EntryUrgency, TradeStrategyDecision
from backend.core.enums import (
    DataQualityStatus,
    ModuleStatus,
    TradePermission,
)


class FixtureStrategyAdapter:
    def __init__(self, signals: list[FixtureSignal]) -> None:
        self.signals = {signal.timestamp: signal for signal in signals}

    def get_adapter_name(self) -> str:
        return "Fixture Strategy Adapter [TEST_ONLY]"

    def get_adapter_type(self) -> StrategyAdapterType:
        return StrategyAdapterType.FIXTURE_TEST_ONLY

    def on_backtest_start(
        self, config: BacktestRunRequest, datasets: list[BacktestDataset]
    ) -> None:
        del config, datasets

    def signal_at(self, timestamp: datetime) -> FixtureSignal | None:
        return self.signals.get(timestamp)

    def evaluate_market_behaviour(
        self, context: HistoricalDecisionContext
    ) -> MarketBehaviourDecision:
        signal = self.signal_at(context.decision_time)
        if signal is None:
            return MarketBehaviourDecision()
        return MarketBehaviourDecision(
            module_status=ModuleStatus.READY,
            market_state="TEST_FIXTURE",
            market_regime="TEST_ONLY",
            preferred_side=signal.side,
            trade_permission=(
                TradePermission.READY_CE if signal.side.value == "CE" else TradePermission.READY_PE
            ),
            raw_confidence_score=100,
            confidence_cap=100,
            final_confidence_score=100,
            reason_summary=[signal.reason, "TEST_ONLY fixture adapter."],
            no_trade_reason="",
            data_quality_status=DataQualityStatus.GOOD,
        )

    def evaluate_trade_strategy(
        self,
        context: HistoricalDecisionContext,
        market_decision: MarketBehaviourDecision,
    ) -> TradeStrategyDecision:
        signal = self.signal_at(context.decision_time)
        if signal is None:
            return TradeStrategyDecision()
        return TradeStrategyDecision(
            module_status=ModuleStatus.READY,
            trade_thesis=signal.reason,
            side=signal.side,
            entry_type="BUY_LIMIT_TEST_FIXTURE",
            entry_readiness=EntryReadiness.READY,
            entry_urgency=EntryUrgency.NORMAL,
            mode_suitability=["BACKTEST_TEST_ONLY"],
            trade_quality_grade="TEST_ONLY",
            initial_sl_plan=(
                f"SELL SL trigger {signal.sl_trigger_price}, limit {signal.sl_limit_price}"
            ),
            target_plan=f"SELL LIMIT {signal.target_limit_price}",
            reason_summary=["Deterministic fixture signal; not production strategy."],
        )

    def on_backtest_end(self, summary: object) -> None:
        del summary
