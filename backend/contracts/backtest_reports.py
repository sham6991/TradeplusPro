"""Backtest alignment, lookahead, equity, reliability, and export contracts."""

from datetime import datetime
from enum import StrEnum

from pydantic import Field

from backend.contracts.common import ContractModel
from backend.core.time_utils import utc_now


class NoLookaheadViolationType(StrEnum):
    FUTURE_CANDLE_ACCESS = "FUTURE_CANDLE_ACCESS"
    FUTURE_INDICATOR_ACCESS = "FUTURE_INDICATOR_ACCESS"
    FUTURE_HIGH_LOW_USED_FOR_DECISION = "FUTURE_HIGH_LOW_USED_FOR_DECISION"
    EXECUTION_BEFORE_ORDER_EXISTS = "EXECUTION_BEFORE_ORDER_EXISTS"
    SAME_CANDLE_AMBIGUITY_UNRESOLVED = "SAME_CANDLE_AMBIGUITY_UNRESOLVED"
    UPLOADED_INDICATOR_LOOKAHEAD_RISK = "UPLOADED_INDICATOR_LOOKAHEAD_RISK"
    FORWARD_FILL_EXECUTION_PRICE = "FORWARD_FILL_EXECUTION_PRICE"
    UNKNOWN = "UNKNOWN"


class NoLookaheadViolation(ContractModel):
    violation_id: str
    timestamp: datetime = Field(default_factory=utc_now)
    decision_time: datetime
    data_timestamp: datetime
    module: str
    severity: str
    violation_type: NoLookaheadViolationType
    message: str
    action_taken: str
    trade_id: str | None = None
    sample_invalidated: bool = True


class BacktestAssumption(ContractModel):
    assumption_id: str
    category: str
    message: str
    affects_reliability: bool = True
    timestamp: datetime | None = None


class EquityCurvePoint(ContractModel):
    timestamp: datetime
    balance: float
    equity: float
    realized_pnl: float
    unrealized_pnl: float
    drawdown: float
    drawdown_percent: float
    trade_id: str | None = None
    event_type: str


class BacktestReliabilityStatus(StrEnum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    UNRELIABLE = "UNRELIABLE"


class BacktestReliabilityReport(ContractModel):
    reliability_status: BacktestReliabilityStatus
    reliability_score: float = Field(ge=0, le=100)
    data_quality_score: float = Field(ge=0, le=100)
    alignment_score: float = Field(ge=0, le=100)
    fill_realism_score: float = Field(ge=0, le=100)
    no_lookahead_score: float = Field(ge=0, le=100)
    sample_validity_score: float = Field(ge=0, le=100)
    charges_confidence: str
    assumptions_count: int
    critical_warnings: list[str] = Field(default_factory=list)
    user_should_trust_results: bool
    recommendation: str


class BacktestExportResult(ContractModel):
    success: bool
    folder: str
    files: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
