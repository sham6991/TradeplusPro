"""Thread-safe newest-tick store for the critical market-data path."""

from __future__ import annotations

from datetime import UTC, datetime
from threading import RLock

from backend.contracts.market_data import CanonicalTick, FreshnessStatus
from backend.core.time_utils import utc_now


class LatestTickStore:
    def __init__(self) -> None:
        self._by_token: dict[int, CanonicalTick] = {}
        self._by_symbol: dict[str, int] = {}
        self._lock = RLock()

    def update_tick(self, tick: CanonicalTick) -> bool:
        token = tick.instrument_token
        if token is None:
            return False
        with self._lock:
            current = self._by_token.get(token)
            if current is not None and self._sort_time(tick) < self._sort_time(current):
                return False
            self._by_token[token] = tick
            self._by_symbol[tick.tradingsymbol.upper()] = token
            return True

    def get_latest_tick(self, token: int) -> CanonicalTick | None:
        with self._lock:
            return self._by_token.get(token)

    def get_latest_tick_by_symbol(self, tradingsymbol: str) -> CanonicalTick | None:
        with self._lock:
            token = self._by_symbol.get(tradingsymbol.upper())
            return self._by_token.get(token) if token is not None else None

    def get_latest_ticks_by_role(self, role: str) -> list[CanonicalTick]:
        with self._lock:
            return [tick for tick in self._by_token.values() if tick.role == role]

    def get_all_latest_ticks(self) -> list[CanonicalTick]:
        with self._lock:
            return list(self._by_token.values())

    def get_tick_age(self, token: int, *, now: datetime | None = None) -> float | None:
        tick = self.get_latest_tick(token)
        if tick is None:
            return None
        timestamp = tick.local_received_timestamp or tick.exchange_timestamp
        if timestamp is None:
            return None
        reference = now or utc_now()
        return max(0.0, (reference - timestamp).total_seconds())

    def mark_stale(self, token: int, reason: str) -> None:
        with self._lock:
            tick = self._by_token.get(token)
            if tick is not None:
                self._by_token[token] = tick.model_copy(
                    update={
                        "freshness_status": FreshnessStatus.LIVE_STALE_UNEXPECTED,
                        "quality_note": reason,
                    }
                )

    def clear(self) -> None:
        with self._lock:
            self._by_token.clear()
            self._by_symbol.clear()

    def snapshot(self) -> list[dict[str, object]]:
        return [tick.model_dump(mode="json") for tick in self.get_all_latest_ticks()]

    def count(self) -> int:
        with self._lock:
            return len(self._by_token)

    @staticmethod
    def _sort_time(tick: CanonicalTick) -> datetime:
        return (
            tick.exchange_timestamp
            or tick.last_trade_time
            or tick.local_received_timestamp
            or datetime.min.replace(tzinfo=UTC)
        )
