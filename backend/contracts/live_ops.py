"""Phase 13 live-operations hardening contracts."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Any
from uuid import uuid4

from pydantic import Field

from backend.contracts.common import ContractModel
from backend.contracts.real_mode import RealTradingMode
from backend.core.time_utils import utc_now


class LiveOpsStatus(StrEnum):
    NOT_STARTED = "NOT_STARTED"
    READY_FOR_PRE_MARKET = "READY_FOR_PRE_MARKET"
    PRE_MARKET_RUNNING = "PRE_MARKET_RUNNING"
    READY_FOR_MARKET_OPEN = "READY_FOR_MARKET_OPEN"
    LIVE_MONITORING = "LIVE_MONITORING"
    DEGRADED = "DEGRADED"
    LOCKDOWN = "LOCKDOWN"
    EOD_RECONCILIATION = "EOD_RECONCILIATION"
    CLOSED = "CLOSED"
    ERROR = "ERROR"


class ChecklistStatus(StrEnum):
    NOT_RUN = "NOT_RUN"
    PASSED = "PASSED"
    FAILED = "FAILED"
    BLOCKED = "BLOCKED"


class MonitoringState(StrEnum):
    NORMAL = "NORMAL"
    WATCH = "WATCH"
    DEGRADED = "DEGRADED"
    HIGH_RISK = "HIGH_RISK"
    LOCKDOWN_REQUIRED = "LOCKDOWN_REQUIRED"
    LOCKED_DOWN = "LOCKED_DOWN"
    MARKET_CLOSED = "MARKET_CLOSED"


class BrokerLatencyState(StrEnum):
    NORMAL = "NORMAL"
    DEGRADED = "DEGRADED"
    HIGH_RISK = "HIGH_RISK"
    UNSAFE = "UNSAFE"
    UNKNOWN = "UNKNOWN"


class ApiRateLimitState(StrEnum):
    NORMAL = "NORMAL"
    CAUTION = "CAUTION"
    DEGRADED = "DEGRADED"
    HIGH_RISK = "HIGH_RISK"
    RATE_LIMITED = "RATE_LIMITED"
    UNKNOWN = "UNKNOWN"


class WebSocketHealthState(StrEnum):
    CONNECTED_HEALTHY = "CONNECTED_HEALTHY"
    CONNECTED_STALE = "CONNECTED_STALE"
    RECONNECTING = "RECONNECTING"
    DISCONNECTED = "DISCONNECTED"
    NO_RECONNECT = "NO_RECONNECT"
    UNSAFE = "UNSAFE"
    UNKNOWN = "UNKNOWN"


class OrderUpdateHealthState(StrEnum):
    FRESH = "FRESH"
    ACCEPTABLE = "ACCEPTABLE"
    STALE = "STALE"
    MISSING = "MISSING"
    UNKNOWN = "UNKNOWN"
    UNSAFE = "UNSAFE"


class SystemHealthState(StrEnum):
    HEALTHY = "HEALTHY"
    DEGRADED = "DEGRADED"
    LOW_DISK = "LOW_DISK"
    WRITE_FAILURE = "WRITE_FAILURE"
    HIGH_RESOURCE_USE = "HIGH_RESOURCE_USE"
    UNSAFE = "UNSAFE"
    UNKNOWN = "UNKNOWN"


class ClockDriftState(StrEnum):
    NORMAL = "NORMAL"
    WARNING = "WARNING"
    BLOCKING = "BLOCKING"
    UNKNOWN = "UNKNOWN"


class NetworkHealthState(StrEnum):
    STABLE = "STABLE"
    UNSTABLE = "UNSTABLE"
    DOWN = "DOWN"
    UNKNOWN = "UNKNOWN"


class HeartbeatState(StrEnum):
    FRESH = "FRESH"
    STALE = "STALE"
    MISSING = "MISSING"
    UNKNOWN = "UNKNOWN"


class IncidentSeverity(StrEnum):
    INFO = "INFO"
    WARNING = "WARNING"
    DEGRADED = "DEGRADED"
    HIGH_RISK = "HIGH_RISK"
    CRITICAL = "CRITICAL"
    LOCKDOWN = "LOCKDOWN"


class LockdownLevel(StrEnum):
    NONE = "NONE"
    PAUSE_NEW_ENTRIES = "PAUSE_NEW_ENTRIES"
    FREEZE_AUTOMATION = "FREEZE_AUTOMATION"
    REAL_MODE_LOCKDOWN = "REAL_MODE_LOCKDOWN"


class EodStatus(StrEnum):
    NOT_STARTED = "NOT_STARTED"
    BLOCK_NEW_ENTRIES = "BLOCK_NEW_ENTRIES"
    RECONCILING = "RECONCILING"
    CLEAR = "CLEAR"
    ACTION_REQUIRED = "ACTION_REQUIRED"
    CLOSED = "CLOSED"


class BackupStatus(StrEnum):
    NOT_CREATED = "NOT_CREATED"
    CREATED = "CREATED"
    BLOCKED_ACTIVE_REAL_TRADE = "BLOCKED_ACTIVE_REAL_TRADE"
    PREVIEW_ONLY = "PREVIEW_ONLY"
    FAILED = "FAILED"


class AuditIntegrityState(StrEnum):
    CLEAN = "CLEAN"
    WARNING = "WARNING"
    FAILED = "FAILED"
    UNKNOWN = "UNKNOWN"


class ProductionReadinessStatus(StrEnum):
    NOT_READY = "NOT_READY"
    READY_FOR_CONTROLLED_1_LOT = "READY_FOR_CONTROLLED_1_LOT"
    LOCKDOWN = "LOCKDOWN"


class LiveOpsScenario(ContractModel):
    """Deterministic scenario input for tests/API smoke checks; never sends broker orders."""

    mock_healthy: bool = False
    broker_latency_ms: int | None = None
    quote_requests_per_second: float | None = None
    historical_requests_per_second: float | None = None
    order_requests_per_second: float | None = None
    other_requests_per_second: float | None = None
    websocket_connected: bool | None = None
    websocket_reconnecting: bool = False
    websocket_last_tick_age_seconds: int | None = None
    websocket_heartbeat_only: bool = False
    order_update_age_seconds: int | None = None
    rest_reconciliation_available: bool = True
    active_real_trade: bool = False
    protective_sl_confirmed: bool = True
    broker_position_unknown: bool = False
    manual_intervention_detected: bool = False
    kill_switch_triggered: bool = False
    audit_write_failure: bool = False
    disk_free_mb: int | None = None
    cpu_percent: float | None = None
    memory_percent: float | None = None
    clock_drift_seconds: float | None = None
    network_packet_loss_percent: float | None = None
    heartbeat_age_seconds: int | None = None
    session_valid_today: bool = False
    instrument_master_fresh_today: bool = False
    selected_contracts_valid: bool = False
    live_data_source: bool = False
    websocket_subscriptions_ready: bool = False
    margins_available: bool = False
    no_unexpected_orders: bool = False
    no_unexpected_positions: bool = False
    unresolved_incidents: bool = False
    missing_checklist_record: bool = False
    missing_protective_sl_record: bool = False
    open_position_at_eod: bool = False
    market_closed: bool = False


class LiveOpsCheckItem(ContractModel):
    item_id: str
    label: str
    category: str
    passed: bool
    required: bool = True
    critical: bool = True
    message: str


class ChecklistReport(ContractModel):
    report_id: str = Field(default_factory=lambda: f"LOC_{uuid4().hex[:12]}")
    generated_at: datetime = Field(default_factory=utc_now)
    checklist_type: str
    status: ChecklistStatus
    items: list[LiveOpsCheckItem] = Field(default_factory=list)
    passed_count: int = 0
    failed_count: int = 0
    blockers: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    no_orders_sent: bool = True
    no_auto_arm: bool = True


class DayStartChecklistReport(ChecklistReport):
    checklist_type: str = "DAY_START"


class PreMarketChecklistReport(ChecklistReport):
    checklist_type: str = "PRE_MARKET"


class BrokerLatencyStatus(ContractModel):
    state: BrokerLatencyState
    measured_latency_ms: int | None = None
    blocks_new_entries: bool = False
    blocks_fast_scalps: bool = False
    blocks_modifications: bool = False
    reason: str = ""
    recommendation: str = ""


class RateLimitStatus(ContractModel):
    state: ApiRateLimitState
    quote_requests_per_second: float = 0
    historical_requests_per_second: float = 0
    order_requests_per_second: float = 0
    other_requests_per_second: float = 0
    blocks_new_entries: bool = False
    bounded_polling_enforced: bool = True
    reason: str = ""


class WebSocketHealthReport(ContractModel):
    state: WebSocketHealthState
    connected: bool = False
    heartbeat_only: bool = False
    last_tick_age_seconds: int | None = None
    subscriptions_ready: bool = False
    blocks_new_entries: bool = False
    requires_fresh_ticks_after_reconnect: bool = True
    reason: str = ""


class OrderUpdateHealthReport(ContractModel):
    state: OrderUpdateHealthState
    last_update_age_seconds: int | None = None
    rest_reconciliation_available: bool = True
    active_real_trade: bool = False
    protective_sl_known: bool = True
    blocks_new_entries: bool = False
    requires_lockdown: bool = False
    reason: str = ""


class SystemHealthReport(ContractModel):
    state: SystemHealthState
    disk_free_mb: int | None = None
    cpu_percent: float | None = None
    memory_percent: float | None = None
    audit_write_ok: bool = True
    blocks_real_arm: bool = False
    reason: str = ""


class ClockDriftReport(ContractModel):
    state: ClockDriftState
    drift_seconds: float | None = None
    warning_threshold_seconds: int = 2
    block_threshold_seconds: int = 5
    blocks_real_arm: bool = False
    reason: str = ""


class NetworkHealthReport(ContractModel):
    state: NetworkHealthState
    packet_loss_percent: float | None = None
    blocks_fast_scalps: bool = False
    blocks_new_entries: bool = False
    reason: str = ""


class HeartbeatReport(ContractModel):
    state: HeartbeatState
    age_seconds: int | None = None
    blocks_real_arm: bool = False
    reason: str = ""


class LiveSessionMonitorReport(ContractModel):
    state: MonitoringState
    active_real_trade: bool = False
    protective_sl_confirmed: bool = True
    blocks_new_entries: bool = False
    freezes_noncritical_modifications: bool = False
    requires_lockdown: bool = False
    reason: str = ""
    recommended_action: str = ""


class LiveOpsIncident(ContractModel):
    incident_id: str = Field(default_factory=lambda: f"LOI_{uuid4().hex[:12]}")
    created_at: datetime = Field(default_factory=utc_now)
    severity: IncidentSeverity
    incident_type: str
    message: str
    lockdown_level: LockdownLevel = LockdownLevel.NONE
    active: bool = True
    requires_user_review: bool = True


class IncidentStatusReport(ContractModel):
    highest_severity: IncidentSeverity = IncidentSeverity.INFO
    active_incidents: list[LiveOpsIncident] = Field(default_factory=list)
    lockdown_level: LockdownLevel = LockdownLevel.NONE
    blocks_new_entries: bool = False
    blocks_real_arm: bool = False
    requires_lockdown: bool = False


class LockdownRequest(ContractModel):
    reason: str
    severity: IncidentSeverity = IncidentSeverity.LOCKDOWN
    level: LockdownLevel = LockdownLevel.REAL_MODE_LOCKDOWN


class LockdownResult(ContractModel):
    lockdown_id: str = Field(default_factory=lambda: f"LOL_{uuid4().hex[:12]}")
    locked_at: datetime = Field(default_factory=utc_now)
    reason: str
    level: LockdownLevel
    real_mode_disarmed: bool = True
    new_entries_paused: bool = True
    automation_frozen: bool = True


class RestartRecoveryReport(ContractModel):
    report_id: str = Field(default_factory=lambda: f"LORR_{uuid4().hex[:12]}")
    generated_at: datetime = Field(default_factory=utc_now)
    status: ChecklistStatus
    unlock_invalidated: bool = True
    unknown_position_locks: bool = False
    active_unprotected_locks: bool = False
    blockers: list[str] = Field(default_factory=list)
    actions: list[str] = Field(default_factory=list)


class EodReconciliationReport(ContractModel):
    report_id: str = Field(default_factory=lambda: f"LOEOD_{uuid4().hex[:12]}")
    generated_at: datetime = Field(default_factory=utc_now)
    status: EodStatus
    new_entries_blocked: bool = True
    positions_flat: bool = True
    orders_reconciled: bool = True
    reports_finalized: bool = False
    blockers: list[str] = Field(default_factory=list)


class EodSquareoffReview(ContractModel):
    review_id: str = Field(default_factory=lambda: f"LOSQ_{uuid4().hex[:12]}")
    generated_at: datetime = Field(default_factory=utc_now)
    status: EodStatus
    no_overnight_hold_default: bool = True
    squareoff_required: bool = False
    message: str = ""


class ReportFinalizationResult(ContractModel):
    finalization_id: str = Field(default_factory=lambda: f"LORF_{uuid4().hex[:12]}")
    generated_at: datetime = Field(default_factory=utc_now)
    finalized: bool = True
    secrets_excluded: bool = True
    output_files: list[str] = Field(default_factory=list)
    checksum: str


class BackupCreateResult(ContractModel):
    backup_id: str = Field(default_factory=lambda: f"LOB_{uuid4().hex[:12]}")
    created_at: datetime = Field(default_factory=utc_now)
    status: BackupStatus
    backup_path: str | None = None
    checksum: str | None = None
    secrets_excluded: bool = True
    restore_preview_only: bool = True
    message: str = ""


class RestorePreviewRequest(ContractModel):
    backup_path: str | None = None


class RestorePreviewResult(ContractModel):
    preview_id: str = Field(default_factory=lambda: f"LORP_{uuid4().hex[:12]}")
    generated_at: datetime = Field(default_factory=utc_now)
    status: BackupStatus = BackupStatus.PREVIEW_ONLY
    apply_performed: bool = False
    secrets_excluded: bool = True
    blocked_reason: str | None = None
    files_that_would_change: list[str] = Field(default_factory=list)


class AuditIntegrityReport(ContractModel):
    report_id: str = Field(default_factory=lambda: f"LOAI_{uuid4().hex[:12]}")
    generated_at: datetime = Field(default_factory=utc_now)
    state: AuditIntegrityState
    missing_records: list[str] = Field(default_factory=list)
    blocks_real_arm: bool = False
    checksum_valid: bool = True


class ChaosDrillRequest(ContractModel):
    drill_id: str = "websocket_disconnect_before_entry"
    scenario: LiveOpsScenario = Field(default_factory=LiveOpsScenario)


class ChaosDrillResult(ContractModel):
    drill_id: str
    generated_at: datetime = Field(default_factory=utc_now)
    mock_only: bool = True
    real_orders_sent: bool = False
    expected_lockdown_or_block: bool = True
    passed: bool = True
    outcome: str


class MockLiveDayReport(ContractModel):
    report_id: str = Field(default_factory=lambda: f"LOMLD_{uuid4().hex[:12]}")
    generated_at: datetime = Field(default_factory=utc_now)
    completed: bool = True
    real_orders_sent: bool = False
    report_files: list[str] = Field(default_factory=list)
    incidents_simulated: list[str] = Field(default_factory=list)


class ParityCheckReport(ContractModel):
    report_id: str = Field(default_factory=lambda: f"LOPAR_{uuid4().hex[:12]}")
    generated_at: datetime = Field(default_factory=utc_now)
    paper_backtest_real_compared: bool = True
    expansion_allowed: bool = False
    drift_warnings: list[str] = Field(default_factory=list)


class SafetyRegressionReport(ContractModel):
    report_id: str = Field(default_factory=lambda: f"LOSR_{uuid4().hex[:12]}")
    generated_at: datetime = Field(default_factory=utc_now)
    passed: bool = True
    market_orders_blocked: bool = True
    sl_m_blocked: bool = True
    one_lot_only: bool = True
    one_active_trade_only: bool = True
    secrets_excluded: bool = True
    no_duplicate_server: bool = True
    expansion_allowed: bool = False
    blockers: list[str] = Field(default_factory=list)


class ProductionReadinessReport(ContractModel):
    report_id: str = Field(default_factory=lambda: f"LOPR_{uuid4().hex[:12]}")
    generated_at: datetime = Field(default_factory=utc_now)
    status: ProductionReadinessStatus
    score: int = Field(ge=0, le=100)
    ready_for_controlled_1_lot: bool = False
    expansion_allowed: bool = False
    blockers: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    required_actions: list[str] = Field(default_factory=list)


class LiveOpsSnapshot(ContractModel):
    snapshot_id: str = Field(default_factory=lambda: f"LOS_{uuid4().hex[:12]}")
    generated_at: datetime = Field(default_factory=utc_now)
    trading_date: str
    app_phase: int
    current_mode: str
    real_mode_state: RealTradingMode
    real_unlock_session_status: str
    live_ops_status: LiveOpsStatus
    day_start_status: ChecklistStatus
    pre_market_status: ChecklistStatus
    session_monitor_status: MonitoringState
    broker_latency_status: BrokerLatencyState
    rate_limit_status: ApiRateLimitState
    websocket_health_status: WebSocketHealthState
    order_update_health_status: OrderUpdateHealthState
    market_data_health_status: str
    broker_execution_health_status: str
    system_health_status: SystemHealthState
    clock_drift_status: ClockDriftState
    network_health_status: NetworkHealthState
    incident_status: IncidentSeverity
    lockdown_status: LockdownLevel
    eod_status: EodStatus
    backup_status: BackupStatus
    audit_integrity_status: AuditIntegrityState
    production_readiness_score: int
    active_blockers: list[str] = Field(default_factory=list)
    active_warnings: list[str] = Field(default_factory=list)
    recommended_user_actions: list[str] = Field(default_factory=list)
    details: dict[str, Any] = Field(default_factory=dict)
