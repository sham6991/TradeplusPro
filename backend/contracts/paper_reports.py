"""Paper reports, readiness, stress, and export contracts."""

from enum import StrEnum

from pydantic import Field

from backend.contracts.common import ContractModel


class RealReadinessStatus(StrEnum):
    READY = "READY"
    CAUTION = "CAUTION"
    NOT_READY = "NOT_READY"


class PaperRealReadiness(ContractModel):
    status: RealReadinessStatus
    score: int = Field(ge=0, le=100)
    reasons: list[str] = Field(default_factory=list)
    recommendation: str
    sessions_completed: int = 0
    trades_closed: int = 0
    mode: str = "PAPER"


class PaperCharges(ContractModel):
    brokerage: float = 0
    stt: float = 0
    exchange_transaction_charges: float = 0
    sebi_charges: float = 0
    gst: float = 0
    stamp_duty: float = 0
    other_charges: float = 0
    total_charges: float = 0
    estimated: bool = True
    model: str = "ZERODHA_LIKE_ESTIMATE"


class PaperSessionSummary(ContractModel):
    paper_account_session_id: str | None
    initial_balance: float
    current_balance: float
    realized_pnl: float
    unrealized_pnl: float
    total_charges: float
    order_count: int
    trade_count: int
    rejected_order_count: int
    cancelled_order_count: int
    sl_limit_miss_count: int
    ltp_fallback_fill_count: int
    gross_pnl: float = 0
    net_pnl: float = 0
    max_drawdown: float = 0
    charges_to_gross_profit_ratio: float | None = None
    mode: str = "PAPER"


class PaperExportRequest(ContractModel):
    include_csv: bool = True
    include_excel: bool = True
    include_json_audit: bool = True


class PaperExportResult(ContractModel):
    success: bool
    folder: str
    files: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    mode: str = "PAPER"


class PaperStressTestRequest(ContractModel):
    scenario_name: str
    severity: int = Field(default=1, ge=1, le=5)


class PaperStressTestResult(ContractModel):
    stress_scenario_id: str
    scenario_name: str
    result: str
    failures_detected: list[str] = Field(default_factory=list)
    safety_blocks_triggered: list[str] = Field(default_factory=list)
    readiness_score_impact: int = 0
    mode: str = "PAPER_STRESS"
