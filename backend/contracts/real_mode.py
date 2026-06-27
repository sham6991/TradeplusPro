"""Phase 12 controlled real-mode safety contracts."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Any
from uuid import uuid4

from pydantic import Field

from backend.contracts.broker_execution import BrokerOrderResult
from backend.contracts.common import ContractModel
from backend.core.time_utils import utc_now

REAL_RISK_CONFIRMATION_PHRASE = "I ACCEPT REAL MONEY RISK"


class RealTradingMode(StrEnum):
    REAL_DISABLED = "REAL_DISABLED"
    REAL_REVIEW_ONLY = "REAL_REVIEW_ONLY"
    REAL_ARMED_DRY_RUN_ONLY = "REAL_ARMED_DRY_RUN_ONLY"
    REAL_CONTROLLED_1_LOT = "REAL_CONTROLLED_1_LOT"
    REAL_LOCKED_INCIDENT = "REAL_LOCKED_INCIDENT"
    REAL_LOCKED_SESSION_EXPIRED = "REAL_LOCKED_SESSION_EXPIRED"
    REAL_LOCKED_RECONCILIATION_REQUIRED = "REAL_LOCKED_RECONCILIATION_REQUIRED"
    REAL_LOCKED_MANUAL_INTERVENTION = "REAL_LOCKED_MANUAL_INTERVENTION"
    REAL_LOCKED_KILL_SWITCH = "REAL_LOCKED_KILL_SWITCH"


class RealGateAction(StrEnum):
    ENTRY = "ENTRY"
    PROTECTIVE_SL = "PROTECTIVE_SL"
    EXIT = "EXIT"
    EMERGENCY_EXIT = "EMERGENCY_EXIT"
    MODIFY = "MODIFY"
    CANCEL = "CANCEL"


class RealOrderPolicy(StrEnum):
    BUY_LIMIT_ENTRY = "BUY_LIMIT_ENTRY"
    SELL_SL_PROTECTIVE = "SELL_SL_PROTECTIVE"
    SELL_LIMIT_EXIT = "SELL_LIMIT_EXIT"
    AGGRESSIVE_SELL_LIMIT_EMERGENCY = "AGGRESSIVE_SELL_LIMIT_EMERGENCY"


class RealChecklistItem(ContractModel):
    item_id: str
    category: str
    label: str
    passed: bool
    required: bool = True
    critical: bool = True
    message: str


class FinalRealReadinessReport(ContractModel):
    report_id: str = Field(default_factory=lambda: f"RR_{uuid4().hex[:12]}")
    generated_at: datetime = Field(default_factory=utc_now)
    ready_for_real_controlled_1_lot: bool = False
    real_order_allowed: bool = False
    real_mode: RealTradingMode = RealTradingMode.REAL_REVIEW_ONLY
    checklist_items: list[RealChecklistItem] = Field(default_factory=list)
    passed_count: int = 0
    failed_count: int = 0
    warning_count: int = 0
    critical_block_count: int = 0
    block_reasons: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    next_required_actions: list[str] = Field(default_factory=list)
    expires_at: datetime | None = None
    source_mode: str = "BACKEND_GATED"
    real_unlock_session_id: str | None = None


class RealRiskConfirmationRequest(ContractModel):
    confirmation_phrase: str
    selected_lots_confirmed: bool = False
    selected_contracts_confirmed: bool = False
    protective_sl_required_confirmed: bool = False
    no_market_order_confirmed: bool = False
    risk_disclosure_accepted: bool = False


class RealRiskConfirmationResult(ContractModel):
    accepted: bool
    confirmation_id: str = Field(default_factory=lambda: f"RC_{uuid4().hex[:12]}")
    message: str
    confirmed_at: datetime | None = None
    errors: list[str] = Field(default_factory=list)


class RealReadinessRunRequest(ContractModel):
    mocked_all_gates_pass: bool = False
    selected_ce_contract: str | None = None
    selected_pe_contract: str | None = None
    selected_side: str = "CE"
    selected_lots: int = Field(default=1, ge=1)
    lot_size: int = Field(default=75, gt=0)
    tick_size: float = Field(default=0.05, gt=0)
    live_source: bool = False
    dry_run_passed: bool = False
    margin_check_passed: bool = False
    reconciliation_clear: bool = False
    module1_ready: bool = False
    module2_ready: bool = False
    valid_sl_plan: bool = False


class RealUnlockSession(ContractModel):
    real_unlock_session_id: str = Field(default_factory=lambda: f"RUS_{uuid4().hex[:12]}")
    created_at: datetime = Field(default_factory=utc_now)
    expires_at: datetime
    trading_date: str
    user_confirmation_time: datetime
    user_confirmation_text: str
    risk_acknowledged: bool
    max_lots_allowed: int = 1
    max_active_trades_allowed: int = 1
    allowed_entry_order_type: str = "LIMIT"
    allowed_protective_sl_order_type: str = "SL"
    allowed_exit_order_type: str = "LIMIT"
    allowed_product: str = "NRML"
    allowed_variety: str = "regular"
    selected_ce_contract: str
    selected_pe_contract: str
    selected_lots: int = 1
    lot_size: int = 75
    tick_size: float = 0.05
    real_mode: RealTradingMode = RealTradingMode.REAL_CONTROLLED_1_LOT
    armed: bool = True
    disarmed: bool = False
    disarm_reason: str | None = None
    last_gate_check_at: datetime | None = None
    gate_status_snapshot_id: str | None = None
    phase: int = 14
    app_version: str = "0.14.0-rc1"
    warnings: list[str] = Field(default_factory=list)


class RealGateToken(ContractModel):
    gate_token_id: str = Field(default_factory=lambda: f"RGT_{uuid4().hex[:12]}")
    action_type: RealGateAction
    created_at: datetime = Field(default_factory=utc_now)
    expires_at: datetime
    real_unlock_session_id: str
    selected_contract: str
    quantity: int
    price: float | None = None
    trigger_price: float | None = None
    dry_run_report_id: str
    readiness_report_id: str
    consumed: bool = False


class RealOrderActionRequest(ContractModel):
    gate_token_id: str | None = None
    tradingsymbol: str
    selected_side: str = "CE"
    lots: int = Field(default=1, ge=1)
    lot_size: int = Field(default=75, gt=0)
    price: float | None = Field(default=None, gt=0)
    trigger_price: float | None = Field(default=None, gt=0)
    order_type: str = "LIMIT"
    product: str = "NRML"
    variety: str = "regular"
    exchange: str = "NFO"
    broker_order_id: str | None = None
    replacement_protective_sl_order_id: str | None = None


class RealIncident(ContractModel):
    incident_id: str = Field(default_factory=lambda: f"RIN_{uuid4().hex[:12]}")
    created_at: datetime = Field(default_factory=utc_now)
    incident_type: str
    severity: str = "CRITICAL"
    message: str
    locked: bool = True
    requires_review: bool = True


class RealTradeJournalEntry(ContractModel):
    journal_id: str = Field(default_factory=lambda: f"RTJ_{uuid4().hex[:12]}")
    created_at: datetime = Field(default_factory=utc_now)
    trade_id: str
    event_type: str
    tradingsymbol: str | None = None
    broker_order_id: str | None = None
    quantity: int = 0
    average_price: float | None = None
    notes: list[str] = Field(default_factory=list)
    module_snapshots: dict[str, Any] = Field(default_factory=dict)


class RealModeStatus(ContractModel):
    real_mode: RealTradingMode
    real_mode_selected: bool = False
    real_mode_review_passed: bool = False
    real_mode_armed: bool = False
    real_unlock_session_active: bool = False
    real_controlled_1_lot_enabled: bool = False
    real_order_allowed: bool = False
    real_entry_allowed: bool = False
    real_protective_sl_allowed: bool = False
    real_exit_allowed: bool = False
    real_modify_allowed: bool = False
    real_cancel_allowed: bool = False
    real_emergency_exit_allowed: bool = False
    active_real_trade_exists: bool = False
    protective_sl_confirmed: bool = False
    reconciliation_clear: bool = False
    real_order_block_reason: str = "Real mode is locked by default."
    real_order_block_reasons: list[str] = Field(default_factory=list)
    last_real_readiness_check_at: datetime | None = None
    real_readiness_report_id: str | None = None
    real_unlock_session_id: str | None = None
    incident_lock: bool = False
    warnings: list[str] = Field(default_factory=list)


class RealExportBundle(ContractModel):
    export_id: str = Field(default_factory=lambda: f"REX_{uuid4().hex[:12]}")
    generated_at: datetime = Field(default_factory=utc_now)
    trades: list[RealTradeJournalEntry] = Field(default_factory=list)
    orders: list[BrokerOrderResult] = Field(default_factory=list)
    incidents: list[RealIncident] = Field(default_factory=list)
    secrets_excluded: bool = True
