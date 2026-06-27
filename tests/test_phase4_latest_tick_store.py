from datetime import UTC, datetime, timedelta

from backend.contracts.market_data import CanonicalTick
from backend.modules.market_data.latest_tick_store import LatestTickStore


def tick(timestamp: datetime, price: float) -> CanonicalTick:
    return CanonicalTick(
        instrument_token=101,
        tradingsymbol="NIFTYFUT",
        exchange="NFO",
        last_price=price,
        exchange_timestamp=timestamp,
        local_received_timestamp=timestamp,
    )


def test_latest_tick_store_keeps_newest_and_snapshots() -> None:
    store = LatestTickStore()
    now = datetime.now(UTC)
    assert store.update_tick(tick(now, 100))
    assert not store.update_tick(tick(now - timedelta(seconds=1), 99))
    assert store.get_latest_tick(101).last_price == 100  # type: ignore[union-attr]
    assert store.get_latest_tick_by_symbol("niftyfut") is not None
    assert store.snapshot()[0]["instrument_token"] == 101
    assert store.get_tick_age(101, now=now + timedelta(seconds=2)) == 2
