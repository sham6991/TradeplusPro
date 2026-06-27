"""Bounded in-memory candle history."""

from __future__ import annotations

from collections import defaultdict, deque
from threading import RLock

from backend.contracts.candles import CanonicalMarketCandle


class CandleStore:
    def __init__(self, retention_count: int = 500) -> None:
        self.retention_count = retention_count
        self._candles: dict[tuple[int, str], deque[CanonicalMarketCandle]] = defaultdict(
            lambda: deque(maxlen=self.retention_count)
        )
        self._lock = RLock()

    def add_or_update_candle(self, candle: CanonicalMarketCandle) -> None:
        key = (candle.instrument_token, candle.timeframe)
        with self._lock:
            items = self._candles[key]
            if items and items[-1].candle_start_time == candle.candle_start_time:
                items[-1] = candle
            else:
                items.append(candle)

    def get_latest_candle(self, token: int, timeframe: str) -> CanonicalMarketCandle | None:
        with self._lock:
            items = self._candles.get((token, timeframe))
            return items[-1] if items else None

    def get_candles(
        self, token: int, timeframe: str, limit: int = 100
    ) -> list[CanonicalMarketCandle]:
        with self._lock:
            items = self._candles.get((token, timeframe), ())
            return list(items)[-max(1, limit) :]

    def get_candles_by_symbol(
        self, tradingsymbol: str, timeframe: str, limit: int = 100
    ) -> list[CanonicalMarketCandle]:
        with self._lock:
            matches = [
                candle
                for (_, item_timeframe), candles in self._candles.items()
                if item_timeframe == timeframe
                for candle in candles
                if candle.tradingsymbol.upper() == tradingsymbol.upper()
            ]
        return sorted(matches, key=lambda item: item.candle_start_time)[-max(1, limit) :]

    def snapshot(self) -> list[dict[str, object]]:
        with self._lock:
            return [
                candle.model_dump(mode="json")
                for candles in self._candles.values()
                for candle in candles
            ]

    def count(self) -> int:
        with self._lock:
            return sum(len(items) for items in self._candles.values())

    def clear(self) -> None:
        with self._lock:
            self._candles.clear()
