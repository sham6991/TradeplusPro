"""Build bounded 1-minute and 3-minute candles from canonical ticks."""

from __future__ import annotations

from datetime import datetime, timedelta

from backend.contracts.candles import (
    CandleQuality,
    CanonicalMarketCandle,
    VolumeStatus,
)
from backend.contracts.market_data import CanonicalTick
from backend.modules.market_data.candle_store import CandleStore


class CandleBuilder:
    TIMEFRAMES = {"1m": 1, "3m": 3}

    def __init__(self, store: CandleStore, *, minimum_complete_ticks: int = 3) -> None:
        self.store = store
        self.minimum_complete_ticks = minimum_complete_ticks
        self._volume_bases: dict[tuple[int, str, datetime], int] = {}

    def process_tick(self, tick: CanonicalTick) -> list[CanonicalMarketCandle]:
        if tick.instrument_token is None or tick.last_price is None:
            return []
        price = tick.last_price
        timestamp = tick.exchange_timestamp or tick.last_trade_time or tick.local_received_timestamp
        if timestamp is None:
            return []
        updated = []
        for timeframe, minutes in self.TIMEFRAMES.items():
            updated.append(self._update_timeframe(tick, price, timestamp, timeframe, minutes))
        return updated

    def _update_timeframe(
        self,
        tick: CanonicalTick,
        price: float,
        timestamp: datetime,
        timeframe: str,
        minutes: int,
    ) -> CanonicalMarketCandle:
        token = tick.instrument_token
        if token is None:
            raise ValueError("Candle tick requires an instrument token")
        start = self._bucket_start(timestamp, minutes)
        end = start + timedelta(minutes=minutes)
        current = self.store.get_latest_candle(token, timeframe)
        if current is not None and current.candle_start_time < start and not current.closed:
            self.store.add_or_update_candle(
                current.model_copy(
                    update={
                        "closed": True,
                        "local_build_time": datetime.now(tz=timestamp.tzinfo),
                    }
                )
            )
            current = None
        if current is None or current.candle_start_time != start:
            is_index = (tick.instrument_type or "").upper() in {"INDEX", "INDICES"}
            volume_status = (
                VolumeStatus.NOT_APPLICABLE
                if is_index
                else VolumeStatus.AVAILABLE
                if tick.volume_traded is not None
                else VolumeStatus.UNAVAILABLE
            )
            base_key = (token, timeframe, start)
            if tick.volume_traded is not None:
                self._volume_bases[base_key] = tick.volume_traded
            quality = (
                CandleQuality.LOCAL_TIME_FALLBACK
                if tick.exchange_timestamp is None
                else CandleQuality.LOW_TICK_COUNT
            )
            candle = CanonicalMarketCandle(
                instrument_token=token,
                tradingsymbol=tick.tradingsymbol,
                exchange=tick.exchange,
                segment=tick.segment,
                instrument_type=tick.instrument_type,
                timeframe=timeframe,
                candle_start_time=start,
                candle_end_time=end,
                open=price,
                high=price,
                low=price,
                close=price,
                volume=None if is_index else 0 if tick.volume_traded is not None else None,
                volume_status=volume_status,
                oi=tick.oi,
                tick_count=1,
                first_tick_time=timestamp,
                last_tick_time=timestamp,
                exchange_timestamp_start=tick.exchange_timestamp,
                exchange_timestamp_end=tick.exchange_timestamp,
                candle_quality=quality,
                source=tick.source,
            )
        else:
            base = self._volume_bases.get((token, timeframe, start), tick.volume_traded or 0)
            volume = (
                max(0, tick.volume_traded - base)
                if tick.volume_traded is not None
                and current.volume_status is VolumeStatus.AVAILABLE
                else current.volume
            )
            tick_count = current.tick_count + 1
            quality = (
                CandleQuality.LOCAL_TIME_FALLBACK
                if current.exchange_timestamp_start is None
                else CandleQuality.COMPLETE
                if tick_count >= self.minimum_complete_ticks
                else CandleQuality.LOW_TICK_COUNT
            )
            candle = current.model_copy(
                update={
                    "high": max(current.high, price),
                    "low": min(current.low, price),
                    "close": price,
                    "volume": volume,
                    "oi": tick.oi if tick.oi is not None else current.oi,
                    "tick_count": tick_count,
                    "last_tick_time": timestamp,
                    "exchange_timestamp_end": tick.exchange_timestamp,
                    "local_build_time": datetime.now(tz=timestamp.tzinfo),
                    "candle_quality": quality,
                }
            )
        self.store.add_or_update_candle(candle)
        return candle

    @staticmethod
    def _bucket_start(timestamp: datetime, minutes: int) -> datetime:
        floored_minute = timestamp.minute - timestamp.minute % minutes
        return timestamp.replace(minute=floored_minute, second=0, microsecond=0)
