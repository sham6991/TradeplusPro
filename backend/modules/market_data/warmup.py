"""Warmup data foundation without indicator or trading behavior."""

from backend.contracts.candles import CanonicalMarketCandle, WarmupResult
from backend.contracts.market_data import WarmupStatus
from backend.modules.market_data.candle_store import CandleStore


class WarmupDataService:
    def __init__(self, candle_store: CandleStore) -> None:
        self.candle_store = candle_store
        self.status = WarmupStatus.NOT_REQUESTED

    def load_canonical(self, candles: list[CanonicalMarketCandle]) -> WarmupResult:
        self.status = WarmupStatus.LOADING
        if not candles:
            self.status = WarmupStatus.UNAVAILABLE
            return WarmupResult(
                status=self.status.value,
                message="No canonical warmup candles were supplied.",
            )
        for candle in candles:
            self.candle_store.add_or_update_candle(candle)
        self.status = WarmupStatus.LOADED
        return WarmupResult(
            status=self.status.value,
            candle_count=len(candles),
            message="Canonical warmup candles loaded; indicators remain unavailable.",
        )
