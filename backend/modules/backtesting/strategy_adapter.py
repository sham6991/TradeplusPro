"""Strategy adapter boundary; Phase 6 contains no final strategy logic."""

from __future__ import annotations

from typing import Protocol

from backend.contracts.backtesting import (
    BacktestDataset,
    BacktestRunRequest,
    HistoricalDecisionContext,
    StrategyAdapterType,
)
from backend.contracts.market_behaviour import MarketBehaviourDecision
from backend.contracts.trade_strategy import TradeStrategyDecision


class BacktestStrategyAdapter(Protocol):
    def get_adapter_name(self) -> str: ...

    def get_adapter_type(self) -> StrategyAdapterType: ...

    def on_backtest_start(
        self, config: BacktestRunRequest, datasets: list[BacktestDataset]
    ) -> None: ...

    def evaluate_market_behaviour(
        self, context: HistoricalDecisionContext
    ) -> MarketBehaviourDecision: ...

    def evaluate_trade_strategy(
        self,
        context: HistoricalDecisionContext,
        market_decision: MarketBehaviourDecision,
    ) -> TradeStrategyDecision: ...

    def on_backtest_end(self, summary: object) -> None: ...


class DisabledStrategyAdapter:
    def get_adapter_name(self) -> str:
        return "Disabled Strategy Adapter"

    def get_adapter_type(self) -> StrategyAdapterType:
        return StrategyAdapterType.DISABLED

    def on_backtest_start(
        self, config: BacktestRunRequest, datasets: list[BacktestDataset]
    ) -> None:
        del config, datasets

    def evaluate_market_behaviour(
        self, context: HistoricalDecisionContext
    ) -> MarketBehaviourDecision:
        del context
        return MarketBehaviourDecision()

    def evaluate_trade_strategy(
        self,
        context: HistoricalDecisionContext,
        market_decision: MarketBehaviourDecision,
    ) -> TradeStrategyDecision:
        del context, market_decision
        return TradeStrategyDecision()

    def on_backtest_end(self, summary: object) -> None:
        del summary
