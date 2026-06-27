"""Replay adapter preserving explicit replay source identity."""

from backend.contracts.trade_strategy import TradeStrategyContext


class ReplayTradeStrategyAdapter:
    @staticmethod
    def adapt(context: TradeStrategyContext) -> TradeStrategyContext:
        return context.model_copy(update={"source_mode": "FAKE_REPLAY"})
