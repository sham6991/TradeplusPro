"""Phase 4 in-memory candle contracts."""

from datetime import datetime
from enum import StrEnum

from pydantic import Field

from backend.contracts.common import ContractModel
from backend.core.time_utils import utc_now


class CandleQuality(StrEnum):
    COMPLETE = "COMPLETE"
    PARTIAL = "PARTIAL"
    REPAIRED = "REPAIRED"
    LOW_TICK_COUNT = "LOW_TICK_COUNT"
    STALE = "STALE"
    INVALID = "INVALID"
    GAP_DETECTED = "GAP_DETECTED"
    EXCHANGE_TIMESTAMP_INVALID = "EXCHANGE_TIMESTAMP_INVALID"
    LOCAL_TIME_FALLBACK = "LOCAL_TIME_FALLBACK"


class VolumeStatus(StrEnum):
    AVAILABLE = "AVAILABLE"
    NOT_APPLICABLE = "NOT_APPLICABLE"
    UNAVAILABLE = "UNAVAILABLE"


class CanonicalMarketCandle(ContractModel):
    instrument_token: int
    tradingsymbol: str
    exchange: str
    segment: str | None = None
    instrument_type: str | None = None
    timeframe: str
    candle_start_time: datetime
    candle_end_time: datetime
    open: float
    high: float
    low: float
    close: float
    volume: int | None = None
    volume_status: VolumeStatus = VolumeStatus.UNAVAILABLE
    oi: int | None = None
    tick_count: int = 0
    first_tick_time: datetime
    last_tick_time: datetime
    exchange_timestamp_start: datetime | None = None
    exchange_timestamp_end: datetime | None = None
    local_build_time: datetime = Field(default_factory=utc_now)
    candle_quality: CandleQuality = CandleQuality.PARTIAL
    data_gap_detected: bool = False
    repaired: bool = False
    closed: bool = False
    source: str


class WarmupRequest(ContractModel):
    instrument_token: int
    timeframe: str
    from_time: datetime
    to_time: datetime
    source: str = "CANONICAL_INPUT"


class WarmupResult(ContractModel):
    status: str
    candle_count: int = 0
    message: str
