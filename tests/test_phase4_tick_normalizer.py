from datetime import UTC, datetime

from backend.contracts.market_data import MarketDataSourceMode
from backend.contracts.subscriptions import (
    SubscriptionMode,
    SubscriptionRecord,
    SubscriptionRole,
)
from backend.modules.market_data.tick_normalizer import TickNormalizer


def subscription(*, instrument_type: str = "CE") -> SubscriptionRecord:
    return SubscriptionRecord(
        instrument_token=1002,
        tradingsymbol="NIFTYCE",
        exchange="NFO",
        segment="NFO-OPT",
        instrument_type=instrument_type,
        role=SubscriptionRole.SELECTED_CE,
        mode=SubscriptionMode.FULL,
    )


def test_tradeable_tick_and_depth_are_normalized() -> None:
    now = datetime.now(UTC)
    result = TickNormalizer().normalize(
        {
            "instrument_token": 1002,
            "last_price": 101.5,
            "volume_traded": 1234,
            "oi": 999,
            "exchange_timestamp": now,
            "depth": {
                "buy": [{"price": 101, "quantity": 20, "orders": 2}],
                "sell": [{"price": 102, "quantity": 15, "orders": 1}],
            },
        },
        subscription(),
        now,
        source_mode=MarketDataSourceMode.FAKE_REPLAY,
    )
    assert result.last_price == 101.5
    assert result.volume_traded == 1234
    assert result.oi == 999
    assert result.best_bid == 101
    assert result.best_ask == 102
    assert result.spread == 1
    assert result.spread_percent is not None


def test_index_tick_never_fabricates_volume() -> None:
    now = datetime.now(UTC)
    result = TickNormalizer().normalize(
        {
            "instrument_token": 1002,
            "last_price": 25000,
            "volume_traded": 999999,
            "exchange_timestamp": now,
        },
        subscription(instrument_type="INDEX"),
        now,
        source_mode=MarketDataSourceMode.FAKE_REPLAY,
    )
    assert result.volume_traded is None
    assert result.depth is None
