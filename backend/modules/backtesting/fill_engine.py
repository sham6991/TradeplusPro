"""Conservative historical OHLC/depth fill simulation."""

from dataclasses import dataclass

from app.settings import Settings
from backend.contracts.backtest_orders import BacktestFillSource
from backend.contracts.backtesting import BacktestFillModel, CanonicalCandle


@dataclass(frozen=True)
class HistoricalFill:
    filled: bool
    quantity: int
    pending_quantity: int
    price: float
    source: BacktestFillSource
    slippage_ticks: int
    reason: str


class BacktestFillEngine:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def buy_limit(
        self,
        candle: CanonicalCandle,
        *,
        limit_price: float,
        quantity: int,
        tick_size: float,
        fill_model: BacktestFillModel,
    ) -> HistoricalFill:
        ask = candle.ask or candle.best_ask
        touched = ask <= limit_price if ask is not None else candle.low <= limit_price
        if not touched:
            return self._miss(quantity, "BUY LIMIT price was not reached.")
        filled_quantity = self._available_depth_quantity(candle, "sell", quantity)
        ticks = self._slippage_ticks(fill_model)
        reference = ask if ask is not None else limit_price
        price = min(limit_price, reference + ticks * tick_size)
        return HistoricalFill(
            filled=filled_quantity > 0,
            quantity=filled_quantity,
            pending_quantity=quantity - filled_quantity,
            price=round(price, 4),
            source=(
                BacktestFillSource.BID_ASK_CANDLE
                if ask is not None
                else BacktestFillSource.OHLC_TOUCH
            ),
            slippage_ticks=ticks,
            reason="BUY LIMIT touched using historical candle information.",
        )

    def sell_limit(
        self,
        candle: CanonicalCandle,
        *,
        limit_price: float,
        quantity: int,
        tick_size: float,
        fill_model: BacktestFillModel,
    ) -> HistoricalFill:
        bid = candle.bid or candle.best_bid
        touched = bid >= limit_price if bid is not None else candle.high >= limit_price
        if not touched:
            return self._miss(quantity, "SELL LIMIT price was not reached.")
        filled_quantity = self._available_depth_quantity(candle, "buy", quantity)
        ticks = self._slippage_ticks(fill_model)
        reference = bid if bid is not None else limit_price
        price = max(limit_price, reference - ticks * tick_size)
        return HistoricalFill(
            filled=filled_quantity > 0,
            quantity=filled_quantity,
            pending_quantity=quantity - filled_quantity,
            price=round(price, 4),
            source=(
                BacktestFillSource.BID_ASK_CANDLE
                if bid is not None
                else BacktestFillSource.OHLC_TOUCH
            ),
            slippage_ticks=ticks,
            reason="SELL LIMIT touched using historical candle information.",
        )

    def _available_depth_quantity(self, candle: CanonicalCandle, side: str, requested: int) -> int:
        if not self.settings.backtest_partial_fill_enabled or not candle.depth:
            return requested
        levels = candle.depth.get(side)
        if not isinstance(levels, (list, tuple)):
            return requested
        available = sum(
            int(level.get("quantity", 0)) for level in levels if isinstance(level, dict)
        )
        return min(requested, available) if available > 0 else requested

    def _slippage_ticks(self, fill_model: BacktestFillModel) -> int:
        if not self.settings.backtest_slippage_enabled:
            return 0
        if fill_model is BacktestFillModel.CONSERVATIVE:
            return self.settings.high_volatility_slippage_ticks
        if fill_model is BacktestFillModel.OPTIMISTIC:
            return 0
        return self.settings.normal_slippage_ticks

    @staticmethod
    def _miss(quantity: int, reason: str) -> HistoricalFill:
        return HistoricalFill(
            filled=False,
            quantity=0,
            pending_quantity=quantity,
            price=0,
            source=BacktestFillSource.UNKNOWN,
            slippage_ticks=0,
            reason=reason,
        )
