from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from backend.contracts.market_data import (
    BacklogState,
    CanonicalTick,
    FreshnessStatus,
    MarketDataQualityLabel,
)
from backend.contracts.subscriptions import (
    SubscriptionMode,
    SubscriptionRecord,
    SubscriptionRole,
    SubscriptionStatus,
)
from backend.modules.market_data.freshness import SmartFreshnessEngine
from backend.modules.market_data.quality import MarketDataQualityScorer

IST = ZoneInfo("Asia/Kolkata")


def record() -> SubscriptionRecord:
    return SubscriptionRecord(
        instrument_token=1,
        tradingsymbol="NIFTYCE",
        exchange="NFO",
        instrument_type="CE",
        role=SubscriptionRole.SELECTED_CE,
        mode=SubscriptionMode.FULL,
        subscribed=True,
        subscription_status=SubscriptionStatus.ACTIVE,
    )


def test_freshness_market_open_stale_and_weekend() -> None:
    engine = SmartFreshnessEngine()
    monday = datetime(2026, 6, 22, 10, 0, tzinfo=IST)
    recent = CanonicalTick(
        instrument_token=1,
        tradingsymbol="NIFTYCE",
        exchange="NFO",
        exchange_timestamp=monday - timedelta(seconds=1),
        local_received_timestamp=monday - timedelta(seconds=1),
    )
    assert (
        engine.classify(recent, record(), now=monday, websocket_connected=True)
        is FreshnessStatus.LIVE_FRESH
    )
    stale = recent.model_copy(
        update={
            "exchange_timestamp": monday - timedelta(seconds=30),
            "local_received_timestamp": monday - timedelta(seconds=30),
        }
    )
    assert (
        engine.classify(stale, record(), now=monday, websocket_connected=True)
        is FreshnessStatus.LIVE_STALE_UNEXPECTED
    )
    saturday = datetime(2026, 6, 20, 10, 0, tzinfo=IST)
    assert (
        engine.classify(stale, record(), now=saturday, websocket_connected=True)
        is FreshnessStatus.WEEKEND_CLOSED_VALID
    )


def test_quality_penalizes_missing_depth_and_stale_data() -> None:
    tick = CanonicalTick(
        instrument_token=1,
        tradingsymbol="NIFTYCE",
        exchange="NFO",
        exchange_timestamp=datetime.now(IST),
        local_received_timestamp=datetime.now(IST),
    )
    scorer = MarketDataQualityScorer()
    score, label, _ = scorer.score(
        tick,
        record(),
        freshness=FreshnessStatus.LIVE_FRESH,
        websocket_connected=True,
        backlog=BacklogState.NORMAL,
    )
    assert score == 80
    assert label is MarketDataQualityLabel.USABLE_WITH_CAUTION
    unsafe_score, unsafe_label, _ = scorer.score(
        tick,
        record(),
        freshness=FreshnessStatus.LIVE_STALE_UNEXPECTED,
        websocket_connected=False,
        backlog=BacklogState.CRITICAL_BACKLOG,
    )
    assert unsafe_score < 50
    assert unsafe_label is MarketDataQualityLabel.UNSAFE
