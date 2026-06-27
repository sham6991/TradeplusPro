"""Live/replay adapter marker for the common strategy context pipeline."""

from backend.contracts.trade_strategy import TradeStrategyContext


class LiveTradeStrategyAdapter:
    @staticmethod
    def adapt(context: TradeStrategyContext) -> TradeStrategyContext:
        return context
