"""Virtual paper account, session, and ledger contracts."""

from datetime import datetime
from enum import StrEnum
from typing import Any

from pydantic import Field

from backend.contracts.common import ContractModel
from backend.core.time_utils import utc_now


class PaperAccountStatus(StrEnum):
    INACTIVE = "INACTIVE"
    ACTIVE = "ACTIVE"
    PAUSED = "PAUSED"
    ERROR_LOCKED = "ERROR_LOCKED"


class PaperSessionStatus(StrEnum):
    NOT_STARTED = "NOT_STARTED"
    ACTIVE = "ACTIVE"
    PAUSED = "PAUSED"
    CLOSED = "CLOSED"
    ERROR_LOCKED = "ERROR_LOCKED"


class PaperLedgerEventType(StrEnum):
    PAPER_SESSION_CREATED = "PAPER_SESSION_CREATED"
    BALANCE_RESET = "BALANCE_RESET"
    ORDER_REQUESTED = "ORDER_REQUESTED"
    ORDER_VALIDATED = "ORDER_VALIDATED"
    ORDER_OPEN = "ORDER_OPEN"
    PREMIUM_BLOCKED = "PREMIUM_BLOCKED"
    ENTRY_PARTIAL_FILL = "ENTRY_PARTIAL_FILL"
    ENTRY_FILLED = "ENTRY_FILLED"
    PROTECTIVE_SL_PLACED = "PROTECTIVE_SL_PLACED"
    ORDER_MODIFIED = "ORDER_MODIFIED"
    ORDER_CANCELLED = "ORDER_CANCELLED"
    ORDER_REJECTED = "ORDER_REJECTED"
    SL_TRIGGERED = "SL_TRIGGERED"
    SL_LIMIT_OPEN = "SL_LIMIT_OPEN"
    SL_LIMIT_FILLED = "SL_LIMIT_FILLED"
    SL_LIMIT_MISSED = "SL_LIMIT_MISSED"
    SL_RECOVERY_STARTED = "SL_RECOVERY_STARTED"
    EXIT_FILLED = "EXIT_FILLED"
    CHARGES_DEDUCTED = "CHARGES_DEDUCTED"
    PNL_POSTED = "PNL_POSTED"
    SESSION_CLOSED = "SESSION_CLOSED"
    EXPORT_COMPLETED = "EXPORT_COMPLETED"
    EXPORT_FAILED = "EXPORT_FAILED"


class PaperAccount(ContractModel):
    account_id: str = "PAPER_ACCOUNT"
    status: PaperAccountStatus = PaperAccountStatus.INACTIVE
    paper_account_session_id: str | None = None
    initial_balance: float = 0
    current_balance: float = 0
    available_balance: float = 0
    blocked_premium: float = 0
    blocked_margin: float = 0
    realized_pnl: float = 0
    unrealized_pnl: float = 0
    total_charges: float = 0
    active_trade_id: str | None = None
    updated_at: datetime = Field(default_factory=utc_now)
    mode: str = "PAPER"


class PaperSession(ContractModel):
    paper_account_session_id: str
    session_start_time: datetime = Field(default_factory=utc_now)
    session_end_time: datetime | None = None
    status: PaperSessionStatus = PaperSessionStatus.ACTIVE
    initial_balance: float
    closing_balance: float | None = None
    fill_model: str
    session_notes: str | None = None
    export_status: str = "NOT_EXPORTED"
    created_by: str = "LOCAL_USER"
    locked_settings_snapshot: dict[str, Any] = Field(default_factory=dict)


class PaperBalanceResetRequest(ContractModel):
    initial_balance: float = Field(gt=0)
    reason: str = Field(min_length=3, max_length=500)
    confirmation: bool = False


class PaperSessionCloseRequest(ContractModel):
    confirmation: bool = False


class PaperLedgerEntry(ContractModel):
    ledger_id: str
    timestamp: datetime = Field(default_factory=utc_now)
    paper_account_session_id: str
    event_type: PaperLedgerEventType
    trade_id: str | None = None
    paper_order_id: str | None = None
    opening_balance: float
    available_balance_before: float
    available_balance_after: float
    blocked_margin_before: float = 0
    blocked_margin_after: float = 0
    blocked_premium_before: float = 0
    blocked_premium_after: float = 0
    realized_pnl: float = 0
    unrealized_pnl: float = 0
    gross_pnl: float = 0
    charges: float = 0
    net_pnl: float = 0
    closing_balance: float
    notes: str = "PAPER mode"
    safe_details: dict[str, Any] = Field(default_factory=dict)
    audit_event_id: str | None = None
