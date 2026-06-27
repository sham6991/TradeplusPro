"""Canonical context inputs and intermediate Market Behaviour evidence."""

from datetime import date, datetime
from enum import StrEnum
from typing import Any
from uuid import uuid4

from pydantic import Field

from backend.contracts.backtesting import CanonicalCandle
from backend.contracts.common import ContractModel
from backend.contracts.market_data import CanonicalTick
from backend.core.time_utils import utc_now


class SessionPhase(StrEnum):
    PRE_MARKET = "PRE_MARKET"
    OPENING_VOLATILITY = "OPENING_VOLATILITY"
    OPENING_RANGE_FORMATION = "OPENING_RANGE_FORMATION"
    POST_OPEN_CONFIRMATION = "POST_OPEN_CONFIRMATION"
    MIDDAY = "MIDDAY"
    AFTERNOON_TREND = "AFTERNOON_TREND"
    CLOSING_VOLATILITY = "CLOSING_VOLATILITY"
    MARKET_CLOSED = "MARKET_CLOSED"
    WEEKEND = "WEEKEND"
    HOLIDAY = "HOLIDAY"
    UNKNOWN = "UNKNOWN"


class GapType(StrEnum):
    FLAT_OPEN = "FLAT_OPEN"
    SMALL_GAP_UP = "SMALL_GAP_UP"
    BIG_GAP_UP = "BIG_GAP_UP"
    SMALL_GAP_DOWN = "SMALL_GAP_DOWN"
    BIG_GAP_DOWN = "BIG_GAP_DOWN"
    GAP_UP_ABOVE_RESISTANCE = "GAP_UP_ABOVE_RESISTANCE"
    GAP_DOWN_BELOW_SUPPORT = "GAP_DOWN_BELOW_SUPPORT"
    GAP_INTO_RESISTANCE = "GAP_INTO_RESISTANCE"
    GAP_INTO_SUPPORT = "GAP_INTO_SUPPORT"
    UNKNOWN = "UNKNOWN"


class TrendDirection(StrEnum):
    UP = "UP"
    DOWN = "DOWN"
    SIDEWAYS = "SIDEWAYS"
    MIXED = "MIXED"
    UNKNOWN = "UNKNOWN"


class BreadthDirection(StrEnum):
    POSITIVE = "POSITIVE"
    NEGATIVE = "NEGATIVE"
    MIXED = "MIXED"
    UNAVAILABLE = "UNAVAILABLE"


class EventRiskLevel(StrEnum):
    NONE = "NONE"
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    EXTREME = "EXTREME"
    UNKNOWN = "UNKNOWN"


class ThetaRiskLevel(StrEnum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    EXTREME = "EXTREME"
    UNKNOWN = "UNKNOWN"


class TrapType(StrEnum):
    NO_TRAP = "NO_TRAP"
    BULL_TRAP = "BULL_TRAP"
    BEAR_TRAP = "BEAR_TRAP"
    FAILED_BREAKOUT = "FAILED_BREAKOUT"
    FAILED_BREAKDOWN = "FAILED_BREAKDOWN"
    LIQUIDITY_SWEEP_HIGH = "LIQUIDITY_SWEEP_HIGH"
    LIQUIDITY_SWEEP_LOW = "LIQUIDITY_SWEEP_LOW"
    GAP_TRAP = "GAP_TRAP"
    VWAP_TRAP = "VWAP_TRAP"
    OR_TRAP = "OR_TRAP"
    UNKNOWN = "UNKNOWN"


class TrapRiskLevel(StrEnum):
    NONE = "NONE"
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    EXTREME = "EXTREME"


class VolatilityRegime(StrEnum):
    LOW_COMPRESSION = "LOW_COMPRESSION"
    NORMAL = "NORMAL"
    HIGH_EXPANSION = "HIGH_EXPANSION"
    EXTREME = "EXTREME"
    CHOPPY_VOLATILE = "CHOPPY_VOLATILE"
    UNKNOWN = "UNKNOWN"


class ManualBreadthInput(ContractModel):
    advancing_count: int = Field(default=0, ge=0)
    declining_count: int = Field(default=0, ge=0)
    unchanged_count: int = Field(default=0, ge=0)
    weighted_breadth_score: float | None = Field(default=None, ge=-100, le=100)


class ManualSectorInput(ContractModel):
    leading_sectors: list[str] = Field(default_factory=list)
    lagging_sectors: list[str] = Field(default_factory=list)
    sector_alignment_score: float | None = Field(default=None, ge=-100, le=100)
    financials_confirming: bool | None = None
    banknifty_confirming: bool | None = None


class MarketContextSnapshot(ContractModel):
    snapshot_id: str = Field(default_factory=lambda: f"CTX_{uuid4().hex[:12]}")
    generated_at: datetime = Field(default_factory=utc_now)
    source_mode: str
    session_phase: SessionPhase = SessionPhase.UNKNOWN
    market_open: bool = False
    market_closed_reason: str | None = None
    nifty_futures_latest: CanonicalTick | None = None
    nifty_spot_latest: CanonicalTick | None = None
    banknifty_latest: CanonicalTick | None = None
    selected_ce_latest: CanonicalTick | None = None
    selected_pe_latest: CanonicalTick | None = None
    futures_1m_candles: tuple[CanonicalCandle, ...] = ()
    futures_3m_candles: tuple[CanonicalCandle, ...] = ()
    spot_1m_candles: tuple[CanonicalCandle, ...] = ()
    banknifty_1m_candles: tuple[CanonicalCandle, ...] = ()
    selected_ce_1m_candles: tuple[CanonicalCandle, ...] = ()
    selected_pe_1m_candles: tuple[CanonicalCandle, ...] = ()
    data_quality_summary: dict[str, Any] = Field(default_factory=dict)
    freshness_summary: dict[str, Any] = Field(default_factory=dict)
    data_quality_score: float = Field(default=0, ge=0, le=100)
    freshness_status: str = "UNKNOWN"
    candle_quality_summary: list[str] = Field(default_factory=list)
    previous_day_high: float | None = None
    previous_day_low: float | None = None
    previous_day_close: float | None = None
    current_day_open: float | None = None
    vwap: float | None = None
    manually_configured_levels: tuple[float, ...] = ()
    opening_range: dict[str, Any] = Field(default_factory=dict)
    previous_day_levels: dict[str, float | None] = Field(default_factory=dict)
    current_day_levels: dict[str, float | None] = Field(default_factory=dict)
    key_levels: list[float] = Field(default_factory=list)
    gap_context: dict[str, Any] = Field(default_factory=dict)
    breadth_snapshot: ManualBreadthInput | None = None
    sector_snapshot: ManualSectorInput | None = None
    event_risk_level: EventRiskLevel = EventRiskLevel.UNKNOWN
    event_name: str | None = None
    selected_option_expiry: date | None = None
    backtest_reliability_score: float | None = Field(default=None, ge=0, le=100)
    backlog_state: str = "NORMAL"
    warnings: list[str] = Field(default_factory=list)


class MarketBehaviourSampleRequest(ContractModel):
    source_mode: str = "MANUAL_TEST"
    evaluation_time: datetime
    futures_candles: list[CanonicalCandle]
    spot_candles: list[CanonicalCandle] = Field(default_factory=list)
    banknifty_candles: list[CanonicalCandle] = Field(default_factory=list)
    selected_ce_candles: list[CanonicalCandle] = Field(default_factory=list)
    selected_pe_candles: list[CanonicalCandle] = Field(default_factory=list)
    data_quality_score: float = Field(default=95, ge=0, le=100)
    freshness_status: str = "LIVE_FRESH"
    previous_day_high: float | None = None
    previous_day_low: float | None = None
    previous_day_close: float | None = None
    vwap: float | None = None
    breadth: ManualBreadthInput | None = None
    sectors: ManualSectorInput | None = None
    event_risk_level: EventRiskLevel = EventRiskLevel.NONE
    event_name: str | None = None
    selected_option_expiry: date | None = None
    backlog_state: str = "NORMAL"
    extra: dict[str, Any] = Field(default_factory=dict)
