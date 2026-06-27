"""Typed Market Behaviour permission output boundary."""

from datetime import datetime
from enum import StrEnum
from typing import Any
from uuid import uuid4

from pydantic import Field

from backend.contracts.common import ContractModel
from backend.core.enums import (
    DataQualityStatus,
    ModuleStatus,
    TradePermission,
    TradeSide,
)
from backend.core.time_utils import utc_now


class ConfidenceGrade(StrEnum):
    A_PLUS = "A_PLUS"
    A = "A"
    B = "B"
    C = "C"
    D = "D"
    NO_TRADE = "NO_TRADE"


class MarketRegime(StrEnum):
    TREND_UP = "TREND_UP"
    TREND_DOWN = "TREND_DOWN"
    RANGE = "RANGE"
    CHOP = "CHOP"
    VOLATILE_EXPANSION = "VOLATILE_EXPANSION"
    VOLATILE_REVERSAL = "VOLATILE_REVERSAL"
    COMPRESSION = "COMPRESSION"
    BREAKOUT = "BREAKOUT"
    BREAKDOWN = "BREAKDOWN"
    FAILED_BREAKOUT = "FAILED_BREAKOUT"
    FAILED_BREAKDOWN = "FAILED_BREAKDOWN"
    GAP_AND_GO = "GAP_AND_GO"
    GAP_FADE = "GAP_FADE"
    TRAP = "TRAP"
    NO_TRADE = "NO_TRADE"
    UNKNOWN = "UNKNOWN"


class MarketSubRegime(StrEnum):
    CLEAN_TREND = "CLEAN_TREND"
    WEAK_TREND = "WEAK_TREND"
    RANGE_CENTER = "RANGE_CENTER"
    RANGE_EDGE = "RANGE_EDGE"
    BREAKOUT_RETEST = "BREAKOUT_RETEST"
    BREAKDOWN_RETEST = "BREAKDOWN_RETEST"
    FIRST_MOVE_EXHAUSTION = "FIRST_MOVE_EXHAUSTION"
    LIQUIDITY_SWEEP = "LIQUIDITY_SWEEP"
    VWAP_HOLD = "VWAP_HOLD"
    VWAP_REJECT = "VWAP_REJECT"
    OR_BREAKOUT = "OR_BREAKOUT"
    OR_BREAKDOWN = "OR_BREAKDOWN"
    EVENT_RISK = "EVENT_RISK"
    EXPIRY_DECAY = "EXPIRY_DECAY"
    DATA_UNSAFE = "DATA_UNSAFE"


class BiasDirection(StrEnum):
    CE = "CE"
    PE = "PE"
    NEUTRAL = "NEUTRAL"
    CONFLICTED = "CONFLICTED"


class BiasStrength(StrEnum):
    NONE = "NONE"
    WEAK = "WEAK"
    MODERATE = "MODERATE"
    STRONG = "STRONG"


class BiasDecayStatus(StrEnum):
    FRESH = "FRESH"
    AGING = "AGING"
    STALE = "STALE"
    EXPIRED = "EXPIRED"
    INVALIDATED = "INVALIDATED"


class MarketBehaviourDecision(ContractModel):
    decision_id: str = Field(default_factory=lambda: f"MB_{uuid4().hex[:12]}")
    generated_at: datetime = Field(default_factory=utc_now)
    source_mode: str = "DISABLED"
    mode: str = "MARKET_BEHAVIOUR"
    session_phase: str = "UNKNOWN"
    module_status: ModuleStatus = ModuleStatus.READY
    market_state: str = "UNAVAILABLE"
    market_regime: str = MarketRegime.UNKNOWN.value
    market_sub_regime: str = MarketSubRegime.DATA_UNSAFE.value
    active_playbook: str | None = None
    playbook_permission: str = "BLOCKED"
    preferred_side: TradeSide = TradeSide.NONE
    trade_permission: TradePermission = TradePermission.NO_TRADE
    raw_confidence_score: float = Field(default=0, ge=0, le=100)
    confidence_cap: float = Field(default=0, ge=0, le=100)
    final_confidence_score: float = Field(default=0, ge=0, le=100)
    confidence_grade: ConfidenceGrade = ConfidenceGrade.NO_TRADE
    confidence_score_breakdown: dict[str, float] = Field(default_factory=dict)
    bias_direction: BiasDirection = BiasDirection.NEUTRAL
    bias_strength: BiasStrength = BiasStrength.NONE
    bias_locked: bool = False
    bias_lock_reason: str | None = None
    bias_decay_status: BiasDecayStatus = BiasDecayStatus.FRESH
    premarket_context: dict[str, Any] = Field(default_factory=dict)
    gap_context: dict[str, Any] = Field(default_factory=dict)
    opening_range_context: dict[str, Any] = Field(default_factory=dict)
    key_level_context: dict[str, Any] = Field(default_factory=dict)
    trend_structure_context: dict[str, Any] = Field(default_factory=dict)
    breadth_context: dict[str, Any] = Field(default_factory=dict)
    sector_leadership_context: dict[str, Any] = Field(default_factory=dict)
    volatility_context: dict[str, Any] = Field(default_factory=dict)
    event_risk_context: dict[str, Any] = Field(default_factory=dict)
    expiry_theta_context: dict[str, Any] = Field(default_factory=dict)
    trap_context: dict[str, Any] = Field(default_factory=dict)
    no_chase_context: dict[str, Any] = Field(default_factory=dict)
    data_quality_status: DataQualityStatus = DataQualityStatus.UNAVAILABLE
    data_quality_score: float = Field(default=0, ge=0, le=100)
    readiness_blocks: list[str] = Field(default_factory=list)
    watch_reasons: list[str] = Field(default_factory=list)
    ready_reasons: list[str] = Field(default_factory=list)
    no_trade_reasons: list[str] = Field(default_factory=list)
    confidence_cap_reasons: list[str] = Field(default_factory=list)
    confirmation_requirements: list[str] = Field(default_factory=list)
    reason_summary: list[str] = Field(default_factory=list)
    user_explanation: str = "Market data is unavailable; no trading permission."
    warnings: list[str] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)
    no_trade_reason: str = "Market Behaviour has not found safe permission."


class MarketBehaviourStatus(ContractModel):
    module_status: ModuleStatus = ModuleStatus.READY
    available: bool = True
    latest_permission: TradePermission = TradePermission.NO_TRADE
    data_ready: bool = False
    supported_modes: list[str] = Field(
        default_factory=lambda: ["LIVE_ZERODHA", "FAKE_REPLAY", "BACKTEST", "MANUAL_TEST"]
    )
    real_trading_locked: bool = True
    order_actions_available: bool = False
    warnings: list[str] = Field(default_factory=list)
    message: str = "Phase 7 Market Behaviour permission engine is ready."
