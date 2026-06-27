"""Depth-first paper fills with explicitly degraded LTP fallback."""

from __future__ import annotations

from app.settings import Settings
from backend.contracts.market_data import CanonicalTick, DepthLevel
from backend.contracts.paper_orders import (
    FillSource,
    PaperFillModel,
    PaperFillResult,
    PaperOrder,
    RealFillConfidence,
    TransactionType,
)


class PaperFillEngine:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def simulate(self, order: PaperOrder, tick: CanonicalTick | None) -> PaperFillResult:
        if tick is None or tick.last_price is None:
            return self._miss(order, "No canonical market tick is available.")
        if self.settings.paper_depth_based_fills_enabled and tick.depth:
            result = self._depth_fill(order, tick)
            if result.filled:
                return result
        if self.settings.paper_ltp_fallback_enabled:
            return self._ltp_fill(order, tick)
        return self._miss(order, "Limit was not marketable and LTP fallback is disabled.")

    def _depth_fill(self, order: PaperOrder, tick: CanonicalTick) -> PaperFillResult:
        depth_key = "sell" if order.transaction_type is TransactionType.BUY else "buy"
        levels = tuple((tick.depth or {}).get(depth_key, ()))
        if not levels:
            return self._miss(order, "Required market-depth side is unavailable.")
        acceptable = [
            level for level in levels if level.quantity > 0 and self._marketable(order, level.price)
        ]
        if not acceptable:
            return self._miss(order, "No depth level satisfies the paper limit price.")
        quantity, notional = self._consume(order.pending_quantity, acceptable)
        if quantity <= 0:
            return self._miss(order, "No executable depth quantity is available.")
        raw_average = notional / quantity
        slippage_ticks = self._slippage_ticks(order)
        slipped = self._apply_slippage(
            raw_average, order.price, order.transaction_type, slippage_ticks, self._tick_size(order)
        )
        confidence = (
            RealFillConfidence.LOW
            if order.fill_model is PaperFillModel.OPTIMISTIC
            else RealFillConfidence.HIGH
            if quantity == order.pending_quantity and tick.quality_score >= 85
            else RealFillConfidence.MEDIUM
        )
        return PaperFillResult(
            filled=True,
            partial=quantity < order.pending_quantity,
            filled_quantity=quantity,
            remaining_quantity=order.pending_quantity - quantity,
            average_price=round(slipped, 4),
            fill_source=FillSource.DEPTH,
            confidence=confidence,
            slippage_ticks=slippage_ticks,
            slippage_amount=round(abs(slipped - raw_average) * quantity, 4),
            reason="Filled against canonical ask depth."
            if depth_key == "sell"
            else "Filled against canonical bid depth.",
            data_quality_at_fill=tick.quality_score,
            simulated_latency_ms=self._latency(),
        )

    def _ltp_fill(self, order: PaperOrder, tick: CanonicalTick) -> PaperFillResult:
        last_price = tick.last_price
        if last_price is None or not self._marketable(order, last_price):
            return self._miss(order, "LTP fallback condition does not satisfy the limit.")
        ticks = self.settings.ltp_fallback_slippage_ticks
        price = self._apply_slippage(
            last_price, order.price, order.transaction_type, ticks, self._tick_size(order)
        )
        return PaperFillResult(
            filled=True,
            filled_quantity=order.pending_quantity,
            remaining_quantity=0,
            average_price=round(price, 4),
            fill_source=FillSource.LTP_FALLBACK,
            confidence=RealFillConfidence.LOW,
            slippage_ticks=ticks,
            slippage_amount=round(abs(price - last_price) * order.pending_quantity, 4),
            reason="Filled using explicitly degraded LTP fallback.",
            data_quality_at_fill=tick.quality_score,
            simulated_latency_ms=self._latency(),
        )

    @staticmethod
    def _consume(quantity: int, levels: list[DepthLevel]) -> tuple[int, float]:
        filled = 0
        notional = 0.0
        for level in levels:
            take = min(quantity - filled, level.quantity)
            filled += take
            notional += take * level.price
            if filled == quantity:
                break
        return filled, notional

    @staticmethod
    def _marketable(order: PaperOrder, market_price: float) -> bool:
        if order.transaction_type is TransactionType.BUY:
            return market_price <= order.price
        return market_price >= order.price

    def _slippage_ticks(self, order: PaperOrder) -> int:
        if order.fill_model is PaperFillModel.OPTIMISTIC:
            return 0
        if order.fill_model is PaperFillModel.CONSERVATIVE:
            return self.settings.high_volatility_slippage_ticks
        return self.settings.normal_slippage_ticks

    @staticmethod
    def _tick_size(order: PaperOrder) -> float:
        # Validation guarantees exchange tick alignment. NFO option price ticks are commonly
        # 0.05, while the instrument master remains authoritative at the manager boundary.
        return 0.05

    @staticmethod
    def _apply_slippage(
        price: float,
        limit: float,
        transaction_type: TransactionType,
        ticks: int,
        tick_size: float,
    ) -> float:
        if transaction_type is TransactionType.BUY:
            return min(limit, price + ticks * tick_size)
        return max(limit, price - ticks * tick_size)

    def _latency(self) -> int:
        if not self.settings.paper_latency_simulation_enabled:
            return 0
        return (self.settings.paper_fill_delay_ms_min + self.settings.paper_fill_delay_ms_max) // 2

    @staticmethod
    def _miss(order: PaperOrder, reason: str) -> PaperFillResult:
        return PaperFillResult(
            filled=False,
            remaining_quantity=order.pending_quantity,
            reason=reason,
        )
