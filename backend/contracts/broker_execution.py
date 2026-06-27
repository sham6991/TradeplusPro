"""Typed Phase 9 broker execution contracts with real-order actions locked."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Any
from uuid import uuid4

from pydantic import Field

from backend.contracts.common import ContractModel
from backend.contracts.market_data import CanonicalInstrument, CanonicalTick
from backend.contracts.trade_strategy import Module3Instruction, TradeStrategyDecision
from backend.core.enums import AppMode, ModuleStatus, TradeSide
from backend.core.time_utils import utc_now


class BrokerExecutionMode(StrEnum):
    DISABLED = "DISABLED"
    DRY_RUN = "DRY_RUN"
    FAKE_BROKER = "FAKE_BROKER"
    PAPER_BRIDGE = "PAPER_BRIDGE"
    REAL_LOCKED = "REAL_LOCKED"
    REAL_ENABLED = "REAL_ENABLED"


class BrokerOrderRole(StrEnum):
    ENTRY = "ENTRY"
    PROTECTIVE_SL = "PROTECTIVE_SL"
    TARGET_EXIT = "TARGET_EXIT"
    STRATEGY_EXIT = "STRATEGY_EXIT"
    EMERGENCY_EXIT = "EMERGENCY_EXIT"
    SQUARE_OFF_EXIT = "SQUARE_OFF_EXIT"


class LocalOrderStatus(StrEnum):
    INTENT_CREATED = "INTENT_CREATED"
    VALIDATION_PENDING = "VALIDATION_PENDING"
    VALIDATED = "VALIDATED"
    DRY_RUN_PASSED = "DRY_RUN_PASSED"
    DRY_RUN_FAILED = "DRY_RUN_FAILED"
    ADAPTER_ACCEPTED = "ADAPTER_ACCEPTED"
    OPEN = "OPEN"
    TRIGGER_PENDING = "TRIGGER_PENDING"
    PARTIALLY_FILLED = "PARTIALLY_FILLED"
    FILLED = "FILLED"
    MODIFY_PENDING = "MODIFY_PENDING"
    CANCEL_PENDING = "CANCEL_PENDING"
    CANCELLED = "CANCELLED"
    REJECTED = "REJECTED"
    UNKNOWN = "UNKNOWN"
    REAL_LOCKED = "REAL_LOCKED"


class TradeExecutionStatus(StrEnum):
    IDLE = "IDLE"
    ENTRY_PENDING = "ENTRY_PENDING"
    ENTRY_PARTIALLY_FILLED = "ENTRY_PARTIALLY_FILLED"
    ENTRY_FILLED = "ENTRY_FILLED"
    SL_PENDING = "SL_PENDING"
    TRADE_PROTECTED = "TRADE_PROTECTED"
    TRADE_ACTIVE = "TRADE_ACTIVE"
    EXIT_PENDING = "EXIT_PENDING"
    TRADE_CLOSED = "TRADE_CLOSED"
    PROTECTION_FAILED = "PROTECTION_FAILED"
    RECONCILIATION_REQUIRED = "RECONCILIATION_REQUIRED"
    ERROR_LOCKED = "ERROR_LOCKED"


class ReconciliationStatus(StrEnum):
    NOT_RUN = "NOT_RUN"
    MATCHED = "MATCHED"
    MISMATCH = "MISMATCH"
    BLOCKED = "BLOCKED"
    MANUAL_INTERVENTION = "MANUAL_INTERVENTION"


class RecoveryStatus(StrEnum):
    CLEAN = "CLEAN"
    PENDING_ORDER_FOUND = "PENDING_ORDER_FOUND"
    ACTIVE_PROTECTED = "ACTIVE_PROTECTED"
    ACTIVE_UNPROTECTED = "ACTIVE_UNPROTECTED"
    UNKNOWN_BROKER_STATE = "UNKNOWN_BROKER_STATE"
    BLOCKED = "BLOCKED"


class KillSwitchStatus(StrEnum):
    ARMED = "ARMED"
    TRIGGERED = "TRIGGERED"


class ChecklistItem(ContractModel):
    check: str
    passed: bool
    required: bool = True
    reason: str


class PreOrderSafetyChecklist(ContractModel):
    checklist_id: str = Field(default_factory=lambda: f"CHK_{uuid4().hex[:12]}")
    execution_mode: BrokerExecutionMode
    items: list[ChecklistItem] = Field(default_factory=list)
    final_allowed: bool = False
    real_execution_allowed: bool = False
    block_reasons: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=utc_now)


class PolicyResult(ContractModel):
    allowed: bool = False
    blocked: bool = True
    policy_name: str = "PHASE_9_LOCKED"
    block_reasons: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class BrokerOrderIntent(ContractModel):
    intent_id: str = Field(default_factory=lambda: f"INT_{uuid4().hex[:12]}")
    source_module: str = "trade_strategy"
    source_decision_id: str | None = None
    module3_instruction_id: str | None = None
    trade_id: str
    side: TradeSide = TradeSide.NONE
    order_role: BrokerOrderRole | str
    intended_action: str = "No action"
    tradingsymbol: str
    instrument_token: int | None = None
    exchange: str = "NFO"
    segment: str | None = "NFO-OPT"
    instrument_type: str | None = None
    transaction_type: str
    order_type: str = "LIMIT"
    product: str = "NRML"
    variety: str = "regular"
    quantity: int = Field(gt=0)
    price: float | None = None
    trigger_price: float | None = None
    validity: str = "DAY"
    tag: str | None = None
    selected_contract_source: str = "USER_SELECTED_MODULE_2"
    source_mode: AppMode | str = AppMode.DRY_RUN
    execution_mode: BrokerExecutionMode = BrokerExecutionMode.DRY_RUN
    dry_run_only: bool = True
    urgency: str = "NORMAL"
    timeout_seconds: int | None = None
    max_modifications: int = 0
    validation_required: bool = True
    margin_check_required: bool = True
    data_freshness_required: bool = True
    broker_safety_required: bool = True
    reason_summary: list[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=utc_now)


class BrokerOrderRequest(ContractModel):
    request_id: str = Field(default_factory=lambda: f"REQ_{uuid4().hex[:12]}")
    idempotency_key: str
    intent_id: str
    trade_id: str
    order_role: BrokerOrderRole
    tradingsymbol: str
    exchange: str = "NFO"
    transaction_type: str
    order_type: str
    product: str = "NRML"
    variety: str = "regular"
    quantity: int = Field(gt=0)
    price: float | None = None
    trigger_price: float | None = None
    validity: str = "DAY"
    tag: str
    source_mode: str = "DRY_RUN"
    execution_mode: BrokerExecutionMode = BrokerExecutionMode.DRY_RUN
    dry_run_only: bool = True
    safety_checklist_id: str
    created_at: datetime = Field(default_factory=utc_now)


class BrokerOrderResult(ContractModel):
    result_id: str = Field(default_factory=lambda: f"RES_{uuid4().hex[:12]}")
    request_id: str
    intent_id: str
    trade_id: str
    adapter_name: str
    execution_mode: BrokerExecutionMode
    action: str
    accepted_by_adapter: bool = False
    broker_order_id: str | None = None
    broker_status: str | None = None
    local_order_status: LocalOrderStatus = LocalOrderStatus.UNKNOWN
    status_message: str
    rejection_reason: str | None = None
    rejection_category: str | None = None
    filled_quantity: int = 0
    pending_quantity: int = 0
    average_price: float | None = None
    raw_response_redacted: dict[str, Any] = Field(default_factory=dict)
    real_order_sent: bool = False
    dry_run: bool = True
    fake_order: bool = False
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)
    warnings: list[str] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)


class CanonicalOrder(ContractModel):
    order_id: str | None = None
    paper_order_id: str | None = None
    backtest_order_id: str | None = None
    broker_order_id: str | None = None
    request_id: str | None = None
    idempotency_key: str | None = None
    trade_id: str
    order_role: str
    tradingsymbol: str
    instrument_token: int | None = None
    exchange: str
    transaction_type: str
    order_type: str
    product: str
    variety: str
    quantity: int
    price: float | None = None
    trigger_price: float | None = None
    status: str
    local_status: LocalOrderStatus = LocalOrderStatus.UNKNOWN
    filled_quantity: int = 0
    pending_quantity: int = 0
    cancelled_quantity: int = 0
    average_price: float | None = None
    created_time: datetime | None = None
    updated_time: datetime | None = None
    filled_time: datetime | None = None
    cancelled_time: datetime | None = None
    rejection_reason: str | None = None
    tag: str | None = None
    modifications_used: int = 0
    source_mode: AppMode | str = AppMode.DRY_RUN


class BrokerTradeSnapshot(ContractModel):
    trade_id: str
    order_id: str
    exchange_order_id: str | None = None
    tradingsymbol: str
    instrument_token: int | None = None
    exchange: str = "NFO"
    product: str = "NRML"
    transaction_type: str
    average_price: float
    quantity: int
    fill_timestamp: datetime = Field(default_factory=utc_now)


class BrokerPositionSnapshot(ContractModel):
    tradingsymbol: str
    exchange: str = "NFO"
    instrument_token: int | None = None
    product: str = "NRML"
    quantity: int = 0
    overnight_quantity: int = 0
    average_price: float = 0
    last_price: float = 0
    pnl: float = 0
    buy_quantity: int = 0
    sell_quantity: int = 0


class BrokerSnapshotBundle(ContractModel):
    orders: list[CanonicalOrder] = Field(default_factory=list)
    trades: list[BrokerTradeSnapshot] = Field(default_factory=list)
    positions: list[BrokerPositionSnapshot] = Field(default_factory=list)
    available_margin: float | None = None
    generated_at: datetime = Field(default_factory=utc_now)


class ExecutionEvent(ContractModel):
    event_id: str = Field(default_factory=lambda: f"EXE_{uuid4().hex[:12]}")
    event_type: str
    message: str
    trade_id: str | None = None
    order_id: str | None = None
    severity: str = "INFO"
    details: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=utc_now)


class TradeExecutionRecord(ContractModel):
    trade_id: str
    status: TradeExecutionStatus = TradeExecutionStatus.IDLE
    side: TradeSide = TradeSide.NONE
    tradingsymbol: str | None = None
    intended_quantity: int = 0
    filled_quantity: int = 0
    protected_quantity: int = 0
    exited_quantity: int = 0
    entry_order_id: str | None = None
    protective_sl_order_id: str | None = None
    exit_order_id: str | None = None
    manual_intervention_detected: bool = False
    reconciliation_required: bool = False
    reason_summary: list[str] = Field(default_factory=list)
    updated_at: datetime = Field(default_factory=utc_now)


class ReconciliationReport(ContractModel):
    report_id: str = Field(default_factory=lambda: f"REC_{uuid4().hex[:12]}")
    status: ReconciliationStatus = ReconciliationStatus.NOT_RUN
    matching_order_ids: list[str] = Field(default_factory=list)
    missing_local_order_ids: list[str] = Field(default_factory=list)
    unknown_broker_order_ids: list[str] = Field(default_factory=list)
    position_mismatches: list[str] = Field(default_factory=list)
    missing_protective_sl_trade_ids: list[str] = Field(default_factory=list)
    manual_intervention_detected: bool = False
    blocks_new_entries: bool = False
    reasons: list[str] = Field(default_factory=list)
    generated_at: datetime = Field(default_factory=utc_now)


class CrashRecoveryReport(ContractModel):
    recovery_id: str = Field(default_factory=lambda: f"CRR_{uuid4().hex[:12]}")
    status: RecoveryStatus = RecoveryStatus.CLEAN
    pending_order_ids: list[str] = Field(default_factory=list)
    active_trade_ids: list[str] = Field(default_factory=list)
    unprotected_trade_ids: list[str] = Field(default_factory=list)
    emergency_action_required: bool = False
    blocks_new_entries: bool = False
    required_user_actions: list[str] = Field(default_factory=list)
    generated_at: datetime = Field(default_factory=utc_now)


class KillSwitchState(ContractModel):
    status: KillSwitchStatus = KillSwitchStatus.ARMED
    triggered: bool = False
    reason: str | None = None
    triggered_at: datetime | None = None
    reset_at: datetime | None = None
    blocks_new_orders: bool = False


class BrokerExecutionState(ContractModel):
    module_status: ModuleStatus = ModuleStatus.READY
    broker_state: str = "DRY_RUN_READY"
    execution_mode: BrokerExecutionMode = BrokerExecutionMode.DRY_RUN
    real_order_allowed: bool = False
    real_order_block_reason: str = "REAL_TRADING_LOCKED_PHASE_9"
    active_trade_exists: bool = False
    pending_order_exists: bool = False
    protective_sl_exists: bool = False
    last_order_status: str | None = None
    modification_count: int = 0
    emergency_action_available: bool = True
    kill_switch: KillSwitchState = Field(default_factory=KillSwitchState)
    reconciliation_status: ReconciliationStatus = ReconciliationStatus.NOT_RUN
    reason_summary: list[str] = Field(
        default_factory=lambda: [
            "Dry-run and fake-broker validation are available.",
            "Real broker place/modify/cancel actions are locked in Phase 9.",
        ]
    )
    generated_at: datetime = Field(default_factory=utc_now)


class BrokerExecutionStatus(ContractModel):
    module: str = "broker_execution"
    status: ModuleStatus = ModuleStatus.READY
    module_status: ModuleStatus = ModuleStatus.READY
    execution_mode: BrokerExecutionMode = BrokerExecutionMode.DRY_RUN
    adapter_name: str = "DryRunBrokerAdapter"
    real_order_execution_enabled: bool = False
    real_order_placement_locked: bool = True
    order_actions_available: bool = True
    local_order_count: int = 0
    event_count: int = 0
    active_trade_count: int = 0
    pending_order_count: int = 0
    kill_switch_triggered: bool = False
    message: str = "Phase 9 broker execution safety engine is ready in DRY_RUN."
    warnings: list[str] = Field(default_factory=list)


class BrokerWorkflowRequest(ContractModel):
    strategy_decision: TradeStrategyDecision | None = None
    instruction: Module3Instruction | None = None
    selected_contract: CanonicalInstrument | None = None
    selected_tick: CanonicalTick | None = None
    trade_id: str | None = None
    order_role: BrokerOrderRole = BrokerOrderRole.ENTRY
    quantity: int | None = Field(default=None, gt=0)
    price: float | None = Field(default=None, gt=0)
    trigger_price: float | None = Field(default=None, gt=0)
    execution_mode: BrokerExecutionMode = BrokerExecutionMode.DRY_RUN
    available_margin: float | None = Field(default=None, ge=0)
    simulate_rejection: bool = False
    simulate_partial_fill_quantity: int | None = Field(default=None, ge=0)


class BrokerModifyRequest(ContractModel):
    broker_order_id: str
    price: float | None = Field(default=None, gt=0)
    trigger_price: float | None = Field(default=None, gt=0)
    quantity: int | None = Field(default=None, gt=0)
    execution_mode: BrokerExecutionMode = BrokerExecutionMode.FAKE_BROKER


class BrokerCancelRequest(ContractModel):
    broker_order_id: str
    replacement_protective_sl_order_id: str | None = None
    execution_mode: BrokerExecutionMode = BrokerExecutionMode.FAKE_BROKER


class FakeFillRequest(ContractModel):
    broker_order_id: str
    filled_quantity: int = Field(gt=0)
    average_price: float = Field(gt=0)


class KillSwitchTriggerRequest(ContractModel):
    reason: str = Field(min_length=3, max_length=300)


class MarginCheckResult(ContractModel):
    checked: bool = False
    sufficient: bool = False
    required_margin: float = 0
    available_margin: float | None = None
    reason: str = "Margin was not checked."
