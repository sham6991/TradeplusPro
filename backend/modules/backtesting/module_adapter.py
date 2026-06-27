"""No-lookahead adapter for the real Module 1 + Module 2 strategy path."""

from backend.contracts.backtesting import (
    BacktestDataset,
    BacktestRunRequest,
    HistoricalDecisionContext,
    StrategyAdapterType,
)
from backend.contracts.market_behaviour import MarketBehaviourDecision
from backend.contracts.trade_strategy import TradeStrategyDecision
from backend.modules.market_behaviour.service import MarketBehaviourService
from backend.modules.trade_strategy.service import TradeStrategyService


class Module1Module2Adapter:
    def __init__(
        self,
        market_behaviour: MarketBehaviourService,
        trade_strategy: TradeStrategyService,
    ) -> None:
        self.market_behaviour = market_behaviour
        self.trade_strategy = trade_strategy

    def get_adapter_name(self) -> str:
        return "Module 1/2 Trade Strategy Adapter"

    def get_adapter_type(self) -> StrategyAdapterType:
        return StrategyAdapterType.MODULE_1_2_REAL

    def on_backtest_start(
        self, config: BacktestRunRequest, datasets: list[BacktestDataset]
    ) -> None:
        del config, datasets

    def evaluate_market_behaviour(
        self, context: HistoricalDecisionContext
    ) -> MarketBehaviourDecision:
        return self.market_behaviour.evaluate_historical(context)

    def evaluate_trade_strategy(
        self,
        context: HistoricalDecisionContext,
        market_decision: MarketBehaviourDecision,
    ) -> TradeStrategyDecision:
        return self.trade_strategy.evaluate_historical(context, market_decision)

    def on_backtest_end(self, summary: object) -> None:
        del summary
