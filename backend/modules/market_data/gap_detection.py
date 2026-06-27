"""Detect market-wide and instrument-specific tick gaps."""

from __future__ import annotations

from datetime import datetime

from backend.contracts.market_data import GapType
from backend.contracts.subscriptions import SubscriptionRecord
from backend.modules.market_data.latest_tick_store import LatestTickStore


class DataGapDetector:
    def detect(
        self,
        subscriptions: list[SubscriptionRecord],
        store: LatestTickStore,
        *,
        now: datetime,
        stale_after_seconds: float = 15,
    ) -> dict[int, GapType]:
        if not subscriptions:
            return {}
        stale: list[int] = []
        result: dict[int, GapType] = {}
        for record in subscriptions:
            age = store.get_tick_age(record.instrument_token, now=now)
            if age is None or age > stale_after_seconds:
                stale.append(record.instrument_token)
        if len(stale) == len(subscriptions):
            return {token: GapType.MARKET_WIDE_GAP for token in stale}
        for token in stale:
            result[token] = GapType.INSTRUMENT_SPECIFIC_GAP
        for record in subscriptions:
            result.setdefault(record.instrument_token, GapType.NO_GAP)
        return result
