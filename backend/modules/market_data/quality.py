"""Deterministic per-instrument market-data quality scoring."""

from backend.contracts.candles import CandleQuality
from backend.contracts.market_data import (
    BacklogState,
    CanonicalTick,
    FreshnessStatus,
    GapType,
    MarketDataQualityLabel,
)
from backend.contracts.subscriptions import (
    SubscriptionMode,
    SubscriptionRecord,
    SubscriptionRole,
    SubscriptionStatus,
)


class MarketDataQualityScorer:
    def score(
        self,
        tick: CanonicalTick | None,
        subscription: SubscriptionRecord,
        *,
        freshness: FreshnessStatus,
        websocket_connected: bool,
        backlog: BacklogState,
        gap: GapType = GapType.NO_GAP,
        candle_quality: CandleQuality | None = None,
    ) -> tuple[float, MarketDataQualityLabel, list[str]]:
        if tick is None:
            return 0, MarketDataQualityLabel.UNAVAILABLE, ["No canonical tick available."]
        score = 100.0
        reasons: list[str] = []
        if not websocket_connected:
            score -= 40
            reasons.append("WebSocket is not connected.")
        freshness_penalty = {
            FreshnessStatus.LIVE_FRESH: 0,
            FreshnessStatus.LIVE_ACCEPTABLE: 5,
            FreshnessStatus.INSTRUMENT_ILLIQUID_BUT_DEPTH_ALIVE: 10,
            FreshnessStatus.LOCAL_TIME_FALLBACK: 15,
            FreshnessStatus.LIVE_DELAYED: 20,
            FreshnessStatus.LIVE_STALE_UNEXPECTED: 55,
            FreshnessStatus.DATA_UNSAFE: 70,
        }.get(freshness, 25)
        score -= freshness_penalty
        if freshness_penalty:
            reasons.append(f"Freshness status is {freshness.value}.")
        if subscription.subscription_status is not SubscriptionStatus.ACTIVE:
            score -= 20
            reasons.append("Subscription has not produced an active tick.")
        needs_depth = (
            subscription.role
            in {
                SubscriptionRole.SELECTED_CE,
                SubscriptionRole.SELECTED_PE,
                SubscriptionRole.ACTIVE_TRADE_OPTION,
            }
            or subscription.mode is SubscriptionMode.FULL
        )
        if needs_depth and not tick.depth:
            score -= 20
            reasons.append("Required market depth is missing.")
        if tick.exchange_timestamp is None:
            score -= 10
            reasons.append("Exchange timestamp is missing.")
        if gap is not GapType.NO_GAP:
            score -= 20
            reasons.append(f"Gap status is {gap.value}.")
        if candle_quality in {
            CandleQuality.GAP_DETECTED,
            CandleQuality.INVALID,
            CandleQuality.STALE,
        }:
            score -= 15
            reasons.append("Latest candle is not safe.")
        if backlog in {BacklogState.SERIOUS_BACKLOG, BacklogState.CRITICAL_BACKLOG}:
            score -= 20
            reasons.append(f"Backlog state is {backlog.value}.")
        score = max(0.0, min(100.0, score))
        return score, self.label(score), reasons

    @staticmethod
    def label(score: float) -> MarketDataQualityLabel:
        if score >= 85:
            return MarketDataQualityLabel.GOOD
        if score >= 70:
            return MarketDataQualityLabel.USABLE_WITH_CAUTION
        if score >= 50:
            return MarketDataQualityLabel.WEAK
        return MarketDataQualityLabel.UNSAFE
