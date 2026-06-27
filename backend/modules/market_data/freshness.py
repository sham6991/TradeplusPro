"""Indian-session and instrument-aware freshness classification."""

from __future__ import annotations

from datetime import datetime, time
from zoneinfo import ZoneInfo

from backend.contracts.market_data import (
    CanonicalTick,
    FreshnessStatus,
    MarketSessionState,
)
from backend.contracts.subscriptions import SubscriptionRecord, SubscriptionRole

MARKET_TZ = ZoneInfo("Asia/Kolkata")


class SmartFreshnessEngine:
    def session_state(self, now: datetime) -> MarketSessionState:
        current = self._market_time(now)
        if current.weekday() >= 5:
            return MarketSessionState.WEEKEND
        clock = current.time()
        if time(9, 0) <= clock < time(9, 15):
            return MarketSessionState.PRE_MARKET
        if time(9, 15) <= clock < time(15, 20):
            return MarketSessionState.MARKET_OPEN
        if time(15, 20) <= clock <= time(15, 30):
            return MarketSessionState.MARKET_CLOSING
        if time(15, 30) < clock <= time(16, 0):
            return MarketSessionState.POST_MARKET
        return MarketSessionState.MARKET_CLOSED

    def classify(
        self,
        tick: CanonicalTick | None,
        subscription: SubscriptionRecord,
        *,
        now: datetime,
        websocket_connected: bool,
    ) -> FreshnessStatus:
        session = self.session_state(now)
        if session is MarketSessionState.WEEKEND:
            return FreshnessStatus.WEEKEND_CLOSED_VALID
        if session is MarketSessionState.HOLIDAY:
            return FreshnessStatus.HOLIDAY_CLOSED_VALID
        if session is MarketSessionState.PRE_MARKET:
            return FreshnessStatus.MARKET_PREOPEN
        if session in {
            MarketSessionState.POST_MARKET,
            MarketSessionState.MARKET_CLOSED,
        }:
            return FreshnessStatus.MARKET_CLOSED_VALID
        if not websocket_connected:
            return FreshnessStatus.WEBSOCKET_DISCONNECTED
        if tick is None:
            return FreshnessStatus.CONNECTION_ALIVE_NO_TICKS
        received = tick.local_received_timestamp
        if received is None:
            return FreshnessStatus.DATA_UNSAFE
        age = max(0.0, (self._market_time(now) - self._market_time(received)).total_seconds())
        depth_age = (
            max(
                0.0,
                (self._market_time(now) - self._market_time(tick.depth_updated_at)).total_seconds(),
            )
            if tick.depth_updated_at
            else None
        )
        if (
            subscription.role in {SubscriptionRole.SELECTED_CE, SubscriptionRole.SELECTED_PE}
            and age > 5
            and depth_age is not None
            and depth_age <= 3
        ):
            return FreshnessStatus.INSTRUMENT_ILLIQUID_BUT_DEPTH_ALIVE
        if tick.exchange_timestamp is None:
            return FreshnessStatus.LOCAL_TIME_FALLBACK
        if age <= 2:
            return FreshnessStatus.LIVE_FRESH
        if age <= 5:
            return FreshnessStatus.LIVE_ACCEPTABLE
        if age <= 15:
            return FreshnessStatus.LIVE_DELAYED
        return FreshnessStatus.LIVE_STALE_UNEXPECTED

    @staticmethod
    def _market_time(value: datetime) -> datetime:
        return (
            value.replace(tzinfo=MARKET_TZ) if value.tzinfo is None else value.astimezone(MARKET_TZ)
        )
