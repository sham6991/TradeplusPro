"""Candle repair guard; never fabricates missing data."""

from backend.contracts.candles import CanonicalMarketCandle


class CandleRepairService:
    def mark_gap(self, candle: CanonicalMarketCandle) -> CanonicalMarketCandle:
        return candle.model_copy(
            update={"data_gap_detected": True, "repaired": False, "closed": True}
        )

    def repair(self, candle: CanonicalMarketCandle) -> CanonicalMarketCandle:
        del candle
        raise NotImplementedError("Reliable candle repair data is unavailable")
