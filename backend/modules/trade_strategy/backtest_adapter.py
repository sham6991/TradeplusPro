"""Backtest adapter enforcing decision-time visibility."""

from backend.contracts.trade_strategy import TradeStrategyContext


class BacktestTradeStrategyAdapter:
    @staticmethod
    def adapt(context: TradeStrategyContext) -> TradeStrategyContext:
        visible_selected = tuple(
            candle
            for candle in context.selected_candles
            if candle.timestamp <= context.evaluation_time
        )
        visible_opposite = tuple(
            candle
            for candle in context.opposite_candles
            if candle.timestamp <= context.evaluation_time
        )
        visible_futures = tuple(
            candle
            for candle in context.futures_candles
            if candle.timestamp <= context.evaluation_time
        )
        return context.model_copy(
            update={
                "source_mode": "BACKTEST",
                "selected_candles": visible_selected,
                "opposite_candles": visible_opposite,
                "futures_candles": visible_futures,
            }
        )
