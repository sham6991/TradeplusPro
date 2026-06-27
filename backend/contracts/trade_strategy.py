"""Typed Phase 8 trade-strategy, management, and review contracts."""

from __future__ import annotations

from datetime import date, datetime
from enum import StrEnum
from typing import Any
from uuid import uuid4

from pydantic import Field, model_validator

from backend.contracts.backtesting import CanonicalCandle, CanonicalTradeResult
from backend.contracts.common import ContractModel
from backend.contracts.market_behaviour import MarketBehaviourDecision
from backend.contracts.market_data import CanonicalInstrument, CanonicalTick
from backend.core.enums import AppMode, DataQualityStatus, ModuleStatus, TradeSide
from backend.core.time_utils import utc_now


class EntryType(StrEnum):
    BREAKOUT_ENTRY = "BREAKOUT_ENTRY"
    PULLBACK_ENTRY = "PULLBACK_ENTRY"
    RETEST_ENTRY = "RETEST_ENTRY"
    VWAP_RECLAIM_ENTRY = "VWAP_RECLAIM_ENTRY"
    VWAP_REJECTION_ENTRY = "VWAP_REJECTION_ENTRY"
    OPENING_RANGE_BREAKOUT_ENTRY = "OPENING_RANGE_BREAKOUT_ENTRY"
    OPENING_RANGE_BREAKDOWN_ENTRY = "OPENING_RANGE_BREAKDOWN_ENTRY"
    GAP_HOLD_ENTRY = "GAP_HOLD_ENTRY"
    GAP_FILL_REVERSAL_ENTRY = "GAP_FILL_REVERSAL_ENTRY"
    MOMENTUM_SCALP_ENTRY = "MOMENTUM_SCALP_ENTRY"
    TREND_CONTINUATION_ENTRY = "TREND_CONTINUATION_ENTRY"
    FAILED_BREAKOUT_REVERSAL_ENTRY = "FAILED_BREAKOUT_REVERSAL_ENTRY"
    FAILED_BREAKDOWN_REVERSAL_ENTRY = "FAILED_BREAKDOWN_REVERSAL_ENTRY"
    COMPRESSION_BREAKOUT_ENTRY = "COMPRESSION_BREAKOUT_ENTRY"
    COMPRESSION_BREAKDOWN_ENTRY = "COMPRESSION_BREAKDOWN_ENTRY"
    RANGE_EDGE_REVERSAL_ENTRY = "RANGE_EDGE_REVERSAL_ENTRY"
    NO_VALID_ENTRY = "NO_VALID_ENTRY"


class EntryReadiness(StrEnum):
    NOT_READY = "NOT_READY"
    WATCH = "WATCH"
    READY = "READY"
    BLOCKED = "BLOCKED"


class EntryUrgency(StrEnum):
    WAIT = "WAIT"
    PATIENT = "PATIENT"
    NORMAL = "NORMAL"
    FAST = "FAST"
    IMMEDIATE = "IMMEDIATE"


class TradeMode(StrEnum):
    SCALPING = "SCALPING"
    TREND_RIDE = "TREND_RIDE"


class ModeSuitability(StrEnum):
    SUITABLE = "SUITABLE"
    WEAK = "WEAK"
    UNSUITABLE = "UNSUITABLE"


class TradeQualityGrade(StrEnum):
    A_PLUS = "A_PLUS"
    A = "A"
    B = "B"
    C = "C"
    NO_TRADE = "NO_TRADE"


class TradeZoneStatus(StrEnum):
    IN_VALID_ZONE = "IN_VALID_ZONE"
    NEAR_VALID_ZONE = "NEAR_VALID_ZONE"
    EXTENDED = "EXTENDED"
    TOO_LATE = "TOO_LATE"
    TOO_EARLY = "TOO_EARLY"
    INVALID_ZONE = "INVALID_ZONE"
    UNKNOWN = "UNKNOWN"


class SLStrategy(StrEnum):
    OPTION_STRUCTURE_SL = "OPTION_STRUCTURE_SL"
    OPTION_PREMIUM_SWING_SL = "OPTION_PREMIUM_SWING_SL"
    FUTURES_STRUCTURE_INVALIDATION_SL = "FUTURES_STRUCTURE_INVALIDATION_SL"
    VWAP_INVALIDATION_SL = "VWAP_INVALIDATION_SL"
    OR_LEVEL_INVALIDATION_SL = "OR_LEVEL_INVALIDATION_SL"
    ATR_BASED_SL = "ATR_BASED_SL"
    HYBRID_STRUCTURE_ATR_SL = "HYBRID_STRUCTURE_ATR_SL"
    EMERGENCY_MINIMUM_SL = "EMERGENCY_MINIMUM_SL"
    INVALID_SL = "INVALID_SL"


class TargetStrategy(StrEnum):
    FIXED_R_MULTIPLE = "FIXED_R_MULTIPLE"
    KEY_LEVEL_TARGET = "KEY_LEVEL_TARGET"
    OR_MEASURED_MOVE = "OR_MEASURED_MOVE"
    VWAP_EXTENSION = "VWAP_EXTENSION"
    OPTION_STRUCTURE_TARGET = "OPTION_STRUCTURE_TARGET"
    TREND_RIDE_TRAIL = "TREND_RIDE_TRAIL"
    SCALP_QUICK_TARGET = "SCALP_QUICK_TARGET"
    HYBRID = "HYBRID"
    NO_VALID_TARGET = "NO_VALID_TARGET"


class InstructionType(StrEnum):
    NO_ACTION = "NO_ACTION"
    PLACE_CONTROLLED_LIMIT_ENTRY = "PLACE_CONTROLLED_LIMIT_ENTRY"
    PLACE_CONTROLLED_LIMIT_ENTRY_WITH_SHORT_TIMEOUT = (
        "PLACE_CONTROLLED_LIMIT_ENTRY_WITH_SHORT_TIMEOUT"
    )
    PLACE_PATIENT_LIMIT_ENTRY = "PLACE_PATIENT_LIMIT_ENTRY"
    PLACE_PROTECTIVE_SL_AFTER_FILL = "PLACE_PROTECTIVE_SL_AFTER_FILL"
    MODIFY_PROTECTIVE_SL = "MODIFY_PROTECTIVE_SL"
    EXIT_USING_CONTROLLED_SELL_LIMIT = "EXIT_USING_CONTROLLED_SELL_LIMIT"
    EXIT_FAST_USING_AGGRESSIVE_SELL_LIMIT = "EXIT_FAST_USING_AGGRESSIVE_SELL_LIMIT"
    REQUEST_EMERGENCY_EXIT = "REQUEST_EMERGENCY_EXIT"
    CANCEL_PENDING_ENTRY = "CANCEL_PENDING_ENTRY"
    PAUSE_MANAGEMENT = "PAUSE_MANAGEMENT"
    FREEZE_STRATEGY = "FREEZE_STRATEGY"
    RECONCILE_BEFORE_ACTION = "RECONCILE_BEFORE_ACTION"


class TimeStopStatus(StrEnum):
    NOT_STARTED = "NOT_STARTED"
    WATCHING = "WATCHING"
    PROGRESS_GOOD = "PROGRESS_GOOD"
    NO_PROGRESS = "NO_PROGRESS"
    EXTENDED_ONCE = "EXTENDED_ONCE"
    TRIGGERED = "TRIGGERED"
    EXIT_REQUIRED = "EXIT_REQUIRED"
    DISABLED = "DISABLED"


class TimeStopAction(StrEnum):
    HOLD = "HOLD"
    TIGHTEN_SL = "TIGHTEN_SL"
    REDUCE_RISK = "REDUCE_RISK"
    EXIT = "EXIT"
    REASSESS = "REASSESS"


class PremiumResponseStatus(StrEnum):
    STRONG = "STRONG"
    ACCEPTABLE = "ACCEPTABLE"
    STALLING = "STALLING"
    FAILING = "FAILING"
    DANGEROUS = "DANGEROUS"


class PremiumRecommendedAction(StrEnum):
    HOLD = "HOLD"
    MONITOR = "MONITOR"
    TIGHTEN_SL = "TIGHTEN_SL"
    REDUCE_RISK = "REDUCE_RISK"
    EXIT = "EXIT"
    HARD_EXIT = "HARD_EXIT"


class ExitReason(StrEnum):
    EMERGENCY_EXIT = "EMERGENCY_EXIT"
    HARD_INVALIDATION_EXIT = "HARD_INVALIDATION_EXIT"
    BROKER_PROTECTIVE_SL_HIT = "BROKER_PROTECTIVE_SL_HIT"
    DATA_OR_ORDER_UNSAFE_EXIT = "DATA_OR_ORDER_UNSAFE_EXIT"
    PREMIUM_FAILURE_EXIT = "PREMIUM_FAILURE_EXIT"
    MARKET_BEHAVIOUR_REVERSAL_EXIT = "MARKET_BEHAVIOUR_REVERSAL_EXIT"
    TIME_STOP_EXIT = "TIME_STOP_EXIT"
    TARGET_REACHED_EXIT = "TARGET_REACHED_EXIT"
    TRAILING_STOP_EXIT = "TRAILING_STOP_EXIT"
    END_OF_DAY_SQUARE_OFF = "END_OF_DAY_SQUARE_OFF"
    MANUAL_EXIT = "MANUAL_EXIT"
    THESIS_INVALIDATED = "THESIS_INVALIDATED"
    SPREAD_DANGEROUS_EXIT = "SPREAD_DANGEROUS_EXIT"
    EXPIRY_DECAY_EXIT = "EXPIRY_DECAY_EXIT"
    NO_EXIT = "NO_EXIT"


class ExitUrgency(StrEnum):
    IMMEDIATE = "IMMEDIATE"
    FAST = "FAST"
    NORMAL = "NORMAL"
    PATIENT = "PATIENT"


class TradeWarningState(StrEnum):
    NONE = "NONE"
    SOFT_WARNING = "SOFT_WARNING"
    HARD_EXIT = "HARD_EXIT"


class AdaptiveSLPhase(StrEnum):
    INITIAL_RISK = "INITIAL_RISK"
    TRADE_PROVING = "TRADE_PROVING"
    RISK_REDUCED = "RISK_REDUCED"
    BREAKEVEN_ZONE = "BREAKEVEN_ZONE"
    PROFIT_LOCKED = "PROFIT_LOCKED"
    TREND_TRAIL = "TREND_TRAIL"
    EXIT_PROTECTION = "EXIT_PROTECTION"


class PartialExitStatus(StrEnum):
    DISABLED = "DISABLED"
    NOT_ELIGIBLE = "NOT_ELIGIBLE"
    ELIGIBLE = "ELIGIBLE"
    RECOMMENDED = "RECOMMENDED"
    EXECUTED_EXTERNALLY = "EXECUTED_EXTERNALLY"
    BLOCKED = "BLOCKED"


class SpreadExitRisk(StrEnum):
    LOW = "LOW"
    MODERATE = "MODERATE"
    HIGH = "HIGH"
    DANGEROUS = "DANGEROUS"
    UNKNOWN = "UNKNOWN"


class ReEntryStatus(StrEnum):
    NOT_APPLICABLE = "NOT_APPLICABLE"
    BLOCKED = "BLOCKED"
    ALLOWED_WITH_FRESH_SETUP = "ALLOWED_WITH_FRESH_SETUP"
    ALLOWED_AFTER_COOLDOWN = "ALLOWED_AFTER_COOLDOWN"
    DISABLED = "DISABLED"


class StrategyRiskState(StrEnum):
    NORMAL = "NORMAL"
    AFTER_LOSS_CAUTION = "AFTER_LOSS_CAUTION"
    AFTER_WIN_DISCIPLINE = "AFTER_WIN_DISCIPLINE"
    DAILY_LOSS_LOCK = "DAILY_LOSS_LOCK"
    PROFIT_PROTECTION = "PROFIT_PROTECTION"
    OVERTRADING_RISK = "OVERTRADING_RISK"
    COOLDOWN = "COOLDOWN"
    ERROR_LOCKED = "ERROR_LOCKED"


class ThesisStatus(StrEnum):
    HEALTHY = "HEALTHY"
    WEAKENING = "WEAKENING"
    INVALIDATED = "INVALIDATED"
    UNKNOWN = "UNKNOWN"
    DATA_UNSAFE = "DATA_UNSAFE"


class TradeThesis(ContractModel):
    thesis_id: str = Field(default_factory=lambda: f"TH_{uuid4().hex[:12]}")
    created_at: datetime = Field(default_factory=utc_now)
    side: TradeSide = TradeSide.NONE
    thesis_name: str = "No valid trade thesis"
    active_playbook: str | None = None
    selected_mode: TradeMode = TradeMode.SCALPING
    entry_type: EntryType = EntryType.NO_VALID_ENTRY
    entry_reason: list[str] = Field(default_factory=list)
    expected_behaviour: list[str] = Field(default_factory=list)
    invalidation_reason: list[str] = Field(default_factory=list)
    continuation_confirmation: list[str] = Field(default_factory=list)
    early_protection_trigger: list[str] = Field(default_factory=list)
    hard_exit_trigger: list[str] = Field(default_factory=list)
    management_plan: list[str] = Field(default_factory=list)
    data_dependencies: list[str] = Field(default_factory=list)
    confidence_dependencies: list[str] = Field(default_factory=list)
    thesis_quality: TradeQualityGrade = TradeQualityGrade.NO_TRADE
    thesis_valid: bool = False
    invalid_reasons: list[str] = Field(default_factory=list)
    user_explanation: str = "No valid thesis is available."


class ContractValidation(ContractModel):
    valid: bool = False
    instrument_key: str | None = None
    side_matches: bool = False
    spread_ok: bool = False
    depth_available: bool = False
    premium_usable: bool = False
    quantity: int = 0
    reasons: list[str] = Field(default_factory=list)


class TradeZoneDecision(ContractModel):
    status: TradeZoneStatus = TradeZoneStatus.UNKNOWN
    reference_price: float | None = None
    trigger_price: float | None = None
    distance_ticks: float | None = None
    reason: list[str] = Field(default_factory=list)


class SLBreathingRoomDecision(ContractModel):
    breathing_room_status: str = "UNAVAILABLE"
    minimum_sl_distance: float | None = None
    recommended_sl_distance: float | None = None
    too_tight_warning: bool = False
    too_wide_warning: bool = False
    final_sl_distance: float | None = None
    reason: list[str] = Field(default_factory=list)


class InitialSLPlan(ContractModel):
    sl_strategy: SLStrategy = SLStrategy.INVALID_SL
    sl_basis: str = "Unavailable"
    entry_reference_price: float | None = None
    initial_sl_trigger: float | None = None
    initial_sl_limit: float | None = None
    sl_buffer: float | None = None
    sl_distance_points: float | None = None
    sl_distance_percent: float | None = None
    sl_distance_ticks: int | None = None
    risk_per_lot: float | None = None
    total_risk_estimate: float | None = None
    breathing_room_required: bool = True
    breathing_room_reason: list[str] = Field(default_factory=list)
    invalidation_level: float | None = None
    tick_rounded: bool = False
    sl_valid: bool = False
    sl_invalid_reason: str | None = "No strategy context."
    module3_protective_sl_instruction: str = "NO_ACTION"


class TargetPlan(ContractModel):
    target_strategy: TargetStrategy = TargetStrategy.NO_VALID_TARGET
    primary_target: float | None = None
    secondary_target: float | None = None
    stretch_target: float | None = None
    target_basis: str = "Unavailable"
    expected_R: float = 0
    minimum_reward_risk: float = 0
    target_valid: bool = False
    target_invalid_reason: str | None = "No strategy context."
    target_extension_allowed: bool = False
    target_extension_conditions: list[str] = Field(default_factory=list)
    target_reduction_conditions: list[str] = Field(default_factory=list)
    module3_target_exit_instruction: str = "NO_ACTION"


class RiskRewardPlan(ContractModel):
    estimated_entry: float | None = None
    estimated_sl: float | None = None
    estimated_target: float | None = None
    risk_points: float = 0
    reward_points: float = 0
    reward_risk_ratio: float = 0
    risk_per_lot: float = 0
    estimated_total_risk: float = 0
    selected_lots: int = 0
    quantity: int = 0
    grade_impact: float = 0
    acceptable: bool = False
    reason: list[str] = Field(default_factory=list)


class Module3Instruction(ContractModel):
    instruction_id: str = Field(default_factory=lambda: f"M3I_{uuid4().hex[:12]}")
    instruction_type: InstructionType = InstructionType.NO_ACTION
    side: TradeSide = TradeSide.NONE
    order_role: str = "NONE"
    intended_action: str = "No execution action."
    urgency: EntryUrgency | ExitUrgency = EntryUrgency.WAIT
    preferred_order_style: str = "CONTROLLED_LIMIT_ONLY"
    timeout_seconds: int | None = None
    max_entry_modifications: int = 0
    max_exit_modifications: int = 0
    entry_limit_price_plan: float | None = None
    protective_sl_plan: dict[str, Any] = Field(default_factory=dict)
    target_exit_plan: dict[str, Any] = Field(default_factory=dict)
    allowed_slippage: float = 0
    cancel_if_not_filled: bool = True
    cancel_reason_if_expired: str = "Strategy signal expired or revalidation failed."
    validation_required: bool = True
    dry_run_required: bool = True
    margin_check_required: bool = True
    data_freshness_required: bool = True
    broker_safety_required: bool = True
    executed: bool = False
    broker_order_id: None = None
    reason_summary: list[str] = Field(default_factory=list)


class TimeStopPlan(ContractModel):
    enabled: bool = True
    deadline_seconds: int | None = None
    deadline_candles: int | None = None
    current_time_in_trade: int = 0
    status: TimeStopStatus = TimeStopStatus.NOT_STARTED
    action_if_no_progress: TimeStopAction = TimeStopAction.REASSESS
    extension_allowed: bool = True
    extension_reason: str | None = None
    hard_exit_after: int | None = None
    reason: list[str] = Field(default_factory=list)


class PremiumResponse(ContractModel):
    premium_response_score: float = Field(default=0, ge=0, le=100)
    premium_response_status: PremiumResponseStatus = PremiumResponseStatus.FAILING
    premium_stall_count: int = 0
    opposite_premium_strength: float | None = None
    selected_premium_structure: str = "UNAVAILABLE"
    spread_status: str = "UNKNOWN"
    premium_failure_reason: list[str] = Field(default_factory=list)
    recommended_action: PremiumRecommendedAction = PremiumRecommendedAction.MONITOR
    reason: list[str] = Field(default_factory=list)


class OppositePremiumStrength(ContractModel):
    opposite_premium_available: bool = False
    opposite_premium_strength_score: float = 0
    opposite_premium_status: str = "UNAVAILABLE"
    selected_vs_opposite_ratio: float | None = None
    warning_level: TradeWarningState = TradeWarningState.NONE
    reason: list[str] = Field(default_factory=list)


class ExitDecision(ContractModel):
    exit_required: bool = False
    exit_reason: ExitReason = ExitReason.NO_EXIT
    exit_priority: int = 99
    exit_urgency: ExitUrgency = ExitUrgency.PATIENT
    soft_warning: bool = False
    hard_exit: bool = False
    module3_instruction: Module3Instruction = Field(default_factory=Module3Instruction)
    reason: list[str] = Field(default_factory=list)
    confirmation_required: bool = True
    cancel_target_first: bool = False
    preserve_protective_sl_until_exit_order_active: bool = True
    data_quality_at_exit: DataQualityStatus = DataQualityStatus.UNAVAILABLE


class AdaptiveSLDecision(ContractModel):
    current_phase: AdaptiveSLPhase = AdaptiveSLPhase.INITIAL_RISK
    next_phase: AdaptiveSLPhase = AdaptiveSLPhase.INITIAL_RISK
    transition_allowed: bool = False
    transition_reason: list[str] = Field(default_factory=list)
    sl_modification_allowed: bool = False
    recommended_sl_trigger: float | None = None
    recommended_sl_limit: float | None = None
    do_not_tighten_reason: list[str] = Field(default_factory=list)
    module3_modify_instruction: Module3Instruction = Field(default_factory=Module3Instruction)
    warnings: list[str] = Field(default_factory=list)


class MfeMaeSnapshot(ContractModel):
    entry_price: float | None = None
    current_price: float | None = None
    max_favorable_price: float | None = None
    max_adverse_price: float | None = None
    mfe: float = 0
    mae: float = 0
    mfe_R: float = 0
    mae_R: float = 0
    current_R: float = 0
    best_R: float = 0
    worst_R: float = 0
    profit_given_back: float = 0
    favorable_progress_status: str = "UNAVAILABLE"
    adverse_pressure_status: str = "UNAVAILABLE"


class PartialExitDecision(ContractModel):
    status: PartialExitStatus = PartialExitStatus.DISABLED
    recommended_fraction: float = 0
    lots_to_exit: int = 0
    reason: list[str] = Field(default_factory=list)


class ExpiryHoldingDecision(ContractModel):
    expiry_holding_allowed: bool = True
    holding_adjustment: str = "NORMAL"
    max_hold_time: int | None = None
    target_adjustment: str = "NONE"
    sl_adjustment: str = "NONE"
    confidence_impact: float = 0
    reason: list[str] = Field(default_factory=list)


class SpreadRiskDecision(ContractModel):
    spread_exit_risk: SpreadExitRisk = SpreadExitRisk.UNKNOWN
    spread_entry_ok: bool = False
    spread_exit_warning: bool = False
    recommended_action: PremiumRecommendedAction = PremiumRecommendedAction.MONITOR
    confidence_impact: float = 0
    reason: list[str] = Field(default_factory=list)


class ReEntryDecision(ContractModel):
    reentry_status: ReEntryStatus = ReEntryStatus.NOT_APPLICABLE
    reentry_allowed: bool = False
    cooldown_remaining: int = 0
    required_quality_grade: TradeQualityGrade = TradeQualityGrade.A
    required_confirmation: list[str] = Field(default_factory=list)
    reason: list[str] = Field(default_factory=list)


class StrategyRiskDecision(ContractModel):
    strategy_risk_state: StrategyRiskState = StrategyRiskState.NORMAL
    entry_allowed: bool = True
    required_quality_grade: TradeQualityGrade = TradeQualityGrade.A
    cooldown_remaining: int = 0
    reason: list[str] = Field(default_factory=lambda: ["Normal strategy risk state."])


class TradeStrategyContext(ContractModel):
    source_mode: str = "DISABLED"
    app_mode: AppMode = AppMode.DRY_RUN
    selected_mode: TradeMode = TradeMode.SCALPING
    selected_side: TradeSide = TradeSide.NONE
    selected_lots: int = Field(default=1, ge=1)
    market_decision: MarketBehaviourDecision = Field(default_factory=MarketBehaviourDecision)
    selected_contract: CanonicalInstrument | None = None
    selected_tick: CanonicalTick | None = None
    opposite_tick: CanonicalTick | None = None
    futures_tick: CanonicalTick | None = None
    selected_candles: tuple[CanonicalCandle, ...] = ()
    opposite_candles: tuple[CanonicalCandle, ...] = ()
    futures_candles: tuple[CanonicalCandle, ...] = ()
    evaluation_time: datetime = Field(default_factory=utc_now)
    active_trade_exists: bool = False
    pending_entry_exists: bool = False
    reentry_requested: bool = False
    fresh_setup: bool = True
    cooldown_remaining_minutes: int = 0
    daily_pnl: float = 0
    consecutive_losses: int = 0
    trades_today: int = 0
    signal_age_seconds: int = 0
    manual_entry_trigger: float | None = None

    @model_validator(mode="after")
    def enforce_visible_history(self) -> TradeStrategyContext:
        if any(c.timestamp > self.evaluation_time for c in self.futures_candles):
            raise ValueError("Future futures candle is not visible at evaluation time")
        if any(c.timestamp > self.evaluation_time for c in self.selected_candles):
            raise ValueError("Future selected-option candle is not visible at evaluation time")
        return self


class TradeStrategySampleRequest(ContractModel):
    context: TradeStrategyContext


class ActiveTradeSnapshot(ContractModel):
    active_trade_id: str
    side: TradeSide
    selected_mode: TradeMode
    entry_type: EntryType
    entry_price: float = Field(gt=0)
    initial_sl_trigger: float = Field(gt=0)
    initial_sl_limit: float = Field(gt=0)
    current_price: float = Field(gt=0)
    best_bid: float | None = Field(default=None, gt=0)
    best_ask: float | None = Field(default=None, gt=0)
    max_favorable_price: float | None = Field(default=None, gt=0)
    max_adverse_price: float | None = Field(default=None, gt=0)
    target_price: float | None = Field(default=None, gt=0)
    selected_lots: int = Field(default=1, ge=1)
    tick_size: float = Field(default=0.05, gt=0)
    spread_percent: float | None = Field(default=None, ge=0)
    time_in_trade_seconds: int = Field(default=0, ge=0)
    candles_in_trade: int = Field(default=0, ge=0)
    premium_stall_count: int = Field(default=0, ge=0)
    selected_premium_change_percent: float = 0
    opposite_premium_change_percent: float | None = None
    futures_aligned: bool = True
    thesis_invalidated: bool = False
    data_quality: DataQualityStatus = DataQualityStatus.GOOD
    protective_sl_active: bool = True
    broker_sl_hit: bool = False
    emergency: bool = False
    market_reversed: bool = False
    manual_exit_requested: bool = False
    end_of_day: bool = False
    expiry: date | None = None
    days_to_expiry: int | None = None
    modifications_used: int = 0
    time_stop_extended: bool = False


class TradeManagementDecision(ContractModel):
    management_id: str = Field(default_factory=lambda: f"TM_{uuid4().hex[:12]}")
    generated_at: datetime = Field(default_factory=utc_now)
    active_trade_id: str
    thesis_status: ThesisStatus = ThesisStatus.UNKNOWN
    premium_response: PremiumResponse = Field(default_factory=PremiumResponse)
    time_stop_status: TimeStopPlan = Field(default_factory=TimeStopPlan)
    sl_phase_decision: AdaptiveSLDecision = Field(default_factory=AdaptiveSLDecision)
    mfe_mae_snapshot: MfeMaeSnapshot = Field(default_factory=MfeMaeSnapshot)
    partial_exit_decision: PartialExitDecision = Field(default_factory=PartialExitDecision)
    expiry_holding_decision: ExpiryHoldingDecision = Field(default_factory=ExpiryHoldingDecision)
    spread_exit_risk: SpreadRiskDecision = Field(default_factory=SpreadRiskDecision)
    trade_warning_state: TradeWarningState = TradeWarningState.NONE
    exit_decision: ExitDecision = Field(default_factory=ExitDecision)
    module3_instruction: Module3Instruction = Field(default_factory=Module3Instruction)
    reason_summary: list[str] = Field(default_factory=list)
    user_explanation: str = "No active-trade management result."


class PostTradeReview(ContractModel):
    review_id: str = Field(default_factory=lambda: f"PTR_{uuid4().hex[:12]}")
    trade_id: str
    generated_at: datetime = Field(default_factory=utc_now)
    mode: AppMode
    side: TradeSide
    entry_type: str | None = None
    trade_thesis: str | None = None
    thesis_valid_at_entry: bool = False
    thesis_result: str = "UNKNOWN"
    entry_quality: str = "UNASSESSED"
    entry_timing: str = "UNASSESSED"
    exit_quality: str = "UNASSESSED"
    exit_reason: str | None = None
    planned_vs_actual_entry: str = "UNAVAILABLE"
    planned_vs_actual_exit: str = "UNAVAILABLE"
    initial_sl_quality: str = "UNASSESSED"
    sl_phase_quality: str = "UNASSESSED"
    premium_response_summary: str = "UNAVAILABLE"
    time_stop_summary: str = "UNAVAILABLE"
    mfe: float | None = None
    mae: float | None = None
    mfe_R: float | None = None
    mae_R: float | None = None
    max_profit_given_back: float | None = None
    charges_impact_if_available: float | None = None
    data_quality_summary: str = "UNAVAILABLE"
    error_classification: str = "MARKET_RANDOMNESS"
    mistakes: list[str] = Field(default_factory=list)
    good_decisions: list[str] = Field(default_factory=list)
    improvement_notes: list[str] = Field(default_factory=list)
    should_reenter_similar_setup: bool = False
    sample_quality: str = "UNVALIDATED"


class PostTradeReviewRequest(ContractModel):
    trade_result: CanonicalTradeResult


class TradeStrategyStatus(ContractModel):
    module_status: ModuleStatus = ModuleStatus.READY
    available: bool = True
    latest_readiness: EntryReadiness = EntryReadiness.NOT_READY
    supported_modes: list[TradeMode] = Field(
        default_factory=lambda: [TradeMode.SCALPING, TradeMode.TREND_RIDE]
    )
    current_risk_state: StrategyRiskState = StrategyRiskState.NORMAL
    real_trading_locked: bool = True
    broker_execution_locked: bool = True
    order_actions_available: bool = False
    warnings: list[str] = Field(default_factory=list)
    message: str = "Phase 8 Trade Strategy engine is ready."


class TradeStrategyDecision(ContractModel):
    decision_id: str = Field(default_factory=lambda: f"TS_{uuid4().hex[:12]}")
    generated_at: datetime = Field(default_factory=utc_now)
    source_mode: str = "DISABLED"
    mode: str = "TRADE_STRATEGY"
    module_status: ModuleStatus = ModuleStatus.READY
    market_decision_id: str | None = None
    market_permission: str = "NO_TRADE"
    preferred_side: TradeSide = TradeSide.NONE
    selected_side: TradeSide = TradeSide.NONE
    side: TradeSide = TradeSide.NONE
    selected_mode: TradeMode = TradeMode.SCALPING
    selected_contract: CanonicalInstrument | None = None
    trade_allowed: bool = False
    trade_blocked: bool = True
    block_reasons: list[str] = Field(
        default_factory=lambda: ["Trade Strategy has not evaluated a safe context."]
    )
    warnings: list[str] = Field(default_factory=list)
    trade_thesis: TradeThesis | str | None = None
    thesis_valid: bool = False
    thesis_invalid_reasons: list[str] = Field(default_factory=list)
    entry_type: EntryType | str = EntryType.NO_VALID_ENTRY
    entry_type_quality: TradeQualityGrade = TradeQualityGrade.NO_TRADE
    entry_type_reason: list[str] = Field(default_factory=list)
    entry_readiness: EntryReadiness = EntryReadiness.NOT_READY
    entry_urgency: EntryUrgency = EntryUrgency.WAIT
    entry_trigger: float | None = None
    entry_zone: TradeZoneDecision = Field(default_factory=TradeZoneDecision)
    entry_price_plan: float | None = None
    entry_timeout_plan: int | None = None
    module3_entry_instruction: Module3Instruction = Field(default_factory=Module3Instruction)
    mode_suitability: ModeSuitability | list[str] = ModeSuitability.UNSUITABLE
    mode_suitability_reason: list[str] = Field(default_factory=list)
    trade_quality_grade: TradeQualityGrade | str = TradeQualityGrade.NO_TRADE
    trade_quality_score: float = 0
    grade_reason: list[str] = Field(default_factory=list)
    real_mode_allowed_by_grade: bool = False
    paper_mode_allowed_by_grade: bool = False
    backtest_mode_allowed_by_grade: bool = False
    contract_validation: ContractValidation = Field(default_factory=ContractValidation)
    initial_sl_plan: InitialSLPlan | str | None = Field(default_factory=InitialSLPlan)
    sl_breathing_room_status: SLBreathingRoomDecision = Field(
        default_factory=SLBreathingRoomDecision
    )
    target_plan: TargetPlan | str | None = Field(default_factory=TargetPlan)
    risk_reward_plan: RiskRewardPlan = Field(default_factory=RiskRewardPlan)
    max_risk_plan: str = "No risk authorized."
    position_sizing_note: str = "Quantity is user lots multiplied by instrument lot size."
    lots_from_user: int = 0
    quantity_plan: int = 0
    time_stop_plan: TimeStopPlan = Field(default_factory=TimeStopPlan)
    premium_response_expectation: PremiumResponse = Field(default_factory=PremiumResponse)
    adaptive_sl_plan: AdaptiveSLDecision = Field(default_factory=AdaptiveSLDecision)
    partial_exit_plan: PartialExitDecision = Field(default_factory=PartialExitDecision)
    reentry_plan: ReEntryDecision = Field(default_factory=ReEntryDecision)
    strategy_risk_state: StrategyRiskDecision = Field(default_factory=StrategyRiskDecision)
    exit_decision: ExitDecision = Field(default_factory=ExitDecision)
    exit_hierarchy_snapshot: list[str] = Field(default_factory=list)
    hard_exit: bool = False
    soft_warning: bool = False
    exit_required: bool = False
    exit_reason: str | None = None
    module3_exit_instruction: Module3Instruction = Field(default_factory=Module3Instruction)
    reason_summary: list[str] = Field(default_factory=list)
    user_explanation: str = "No trade: strategy context has not been evaluated."
    missing_confirmations: list[str] = Field(default_factory=list)
    confirmation_requirements: list[str] = Field(default_factory=list)
    invalidation_conditions: list[str] = Field(default_factory=list)
    audit_notes: list[str] = Field(
        default_factory=lambda: [
            "Module 2 produces decisions and Module 3 instructions only.",
            "No broker, paper, or backtest order was executed.",
        ]
    )
