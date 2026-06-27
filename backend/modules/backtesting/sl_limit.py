"""Historical SELL SL trigger, fill, ambiguity, and miss simulation."""

from dataclasses import dataclass

from backend.contracts.backtest_orders import BacktestFillSource
from backend.contracts.backtesting import (
    BacktestFillModel,
    CanonicalCandle,
    IntrabarAssumption,
    SameCandleRule,
)
from backend.modules.backtesting.fill_engine import BacktestFillEngine


@dataclass(frozen=True)
class SlLimitOutcome:
    triggered: bool
    filled: bool
    missed: bool
    price: float
    source: BacktestFillSource
    ambiguous: bool
    resolution: str


class BacktestSlLimitSimulator:
    def __init__(self, fill_engine: BacktestFillEngine) -> None:
        self.fill_engine = fill_engine

    def evaluate(
        self,
        candle: CanonicalCandle,
        *,
        trigger_price: float,
        limit_price: float,
        quantity: int,
        tick_size: float,
        fill_model: BacktestFillModel,
        intrabar: IntrabarAssumption,
        same_candle_rule: SameCandleRule,
    ) -> SlLimitOutcome:
        if candle.low > trigger_price:
            return SlLimitOutcome(
                False, False, False, 0, BacktestFillSource.UNKNOWN, False, "NOT_TRIGGERED"
            )
        if candle.open < limit_price and candle.high < limit_price:
            return SlLimitOutcome(
                True,
                False,
                True,
                0,
                BacktestFillSource.OHLC_TOUCH,
                False,
                "GAP_THROUGH_SL_LIMIT",
            )
        ambiguous = candle.low < limit_price < candle.high
        if ambiguous and same_candle_rule is SameCandleRule.BLOCK_SAME_CANDLE_EXIT:
            return SlLimitOutcome(
                True,
                False,
                False,
                0,
                BacktestFillSource.UNKNOWN,
                True,
                "BLOCKED_AMBIGUOUS_SAME_CANDLE",
            )
        fill = self.fill_engine.sell_limit(
            candle,
            limit_price=limit_price,
            quantity=quantity,
            tick_size=tick_size,
            fill_model=fill_model,
        )
        return SlLimitOutcome(
            triggered=True,
            filled=fill.filled,
            missed=not fill.filled and candle.close < limit_price,
            price=fill.price,
            source=fill.source,
            ambiguous=ambiguous,
            resolution=(
                "CONSERVATIVE_ADVERSE_FIRST"
                if ambiguous
                and intrabar
                in {
                    IntrabarAssumption.CONSERVATIVE,
                    IntrabarAssumption.OHLC_ONLY_CONSERVATIVE,
                }
                else "SELL_SL_LIMIT_EVALUATED"
            ),
        )
