from datetime import UTC, datetime, timedelta

from backend.contracts.candles import CandleQuality, VolumeStatus
from backend.contracts.market_data import CanonicalTick
from backend.modules.market_data.candle_builder import CandleBuilder
from backend.modules.market_data.candle_store import CandleStore


def make_tick(
    timestamp: datetime,
    price: float,
    volume: int | None,
    *,
    instrument_type: str = "FUT",
) -> CanonicalTick:
    return CanonicalTick(
        instrument_token=1001,
        tradingsymbol="NIFTYFUT",
        exchange="NFO",
        instrument_type=instrument_type,
        last_price=price,
        volume_traded=volume,
        oi=500,
        exchange_timestamp=timestamp,
        local_received_timestamp=timestamp,
        source="FAKE_REPLAY",
    )


def test_one_and_three_minute_candles_and_volume_delta() -> None:
    store = CandleStore()
    builder = CandleBuilder(store)
    start = datetime(2026, 6, 19, 9, 15, tzinfo=UTC)
    for offset, price, volume in ((0, 100, 1000), (10, 105, 1010), (20, 98, 1030)):
        builder.process_tick(make_tick(start + timedelta(seconds=offset), price, volume))
    one = store.get_latest_candle(1001, "1m")
    three = store.get_latest_candle(1001, "3m")
    assert one is not None and three is not None
    assert (one.open, one.high, one.low, one.close) == (100, 105, 98, 98)
    assert one.volume == 30
    assert one.candle_quality is CandleQuality.COMPLETE
    assert three.tick_count == 3


def test_index_candle_volume_is_not_applicable() -> None:
    store = CandleStore()
    builder = CandleBuilder(store)
    now = datetime.now(UTC)
    builder.process_tick(make_tick(now, 25000, None, instrument_type="INDEX"))
    candle = store.get_latest_candle(1001, "1m")
    assert candle is not None
    assert candle.volume is None
    assert candle.volume_status is VolumeStatus.NOT_APPLICABLE
