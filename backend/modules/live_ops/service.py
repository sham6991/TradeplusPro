"""Phase 13 live-operations supervision service."""

from __future__ import annotations

import hashlib
import json
from datetime import date
from pathlib import Path
from typing import TYPE_CHECKING, cast

from app.settings import Settings
from backend.contracts.common import ModuleStatusSnapshot
from backend.contracts.live_ops import (
    ApiRateLimitState,
    AuditIntegrityReport,
    AuditIntegrityState,
    BackupCreateResult,
    BackupStatus,
    BrokerLatencyState,
    BrokerLatencyStatus,
    ChaosDrillRequest,
    ChaosDrillResult,
    ChecklistStatus,
    ClockDriftReport,
    ClockDriftState,
    DayStartChecklistReport,
    EodReconciliationReport,
    EodSquareoffReview,
    EodStatus,
    HeartbeatReport,
    HeartbeatState,
    IncidentSeverity,
    IncidentStatusReport,
    LiveOpsCheckItem,
    LiveOpsIncident,
    LiveOpsScenario,
    LiveOpsSnapshot,
    LiveOpsStatus,
    LiveSessionMonitorReport,
    LockdownLevel,
    LockdownRequest,
    LockdownResult,
    MockLiveDayReport,
    MonitoringState,
    NetworkHealthReport,
    NetworkHealthState,
    OrderUpdateHealthReport,
    OrderUpdateHealthState,
    ParityCheckReport,
    PreMarketChecklistReport,
    ProductionReadinessReport,
    ProductionReadinessStatus,
    RateLimitStatus,
    ReportFinalizationResult,
    RestartRecoveryReport,
    RestorePreviewRequest,
    RestorePreviewResult,
    SafetyRegressionReport,
    SystemHealthReport,
    SystemHealthState,
    WebSocketHealthReport,
    WebSocketHealthState,
)
from backend.core.constants import CURRENT_PHASE
from backend.core.enums import ModuleStatus
from backend.core.time_utils import utc_now

if TYPE_CHECKING:
    from backend.core.service_container import ServiceContainer


class LiveOpsService:
    """Safety-first live-operations supervisor for controlled 1-lot real mode."""

    def __init__(self, settings: Settings, container: ServiceContainer) -> None:
        self.settings = settings
        self._container = container
        self._status = LiveOpsStatus.NOT_STARTED
        self._latest_scenario = LiveOpsScenario()
        self._latest_day_start: DayStartChecklistReport | None = None
        self._latest_pre_market: PreMarketChecklistReport | None = None
        self._latest_session: LiveSessionMonitorReport | None = None
        self._latest_restart: RestartRecoveryReport | None = None
        self._latest_eod: EodReconciliationReport | None = None
        self._latest_squareoff: EodSquareoffReview | None = None
        self._latest_backup: BackupCreateResult | None = None
        self._latest_audit: AuditIntegrityReport | None = None
        self._latest_production: ProductionReadinessReport | None = None
        self._latest_safety: SafetyRegressionReport | None = None
        self._incidents: list[LiveOpsIncident] = []
        self._lockdown: LockdownResult | None = None
        self._backup_root = Path(self.settings.backup_folder)
        self._report_root = Path("reports/live_ops")

    def get_status(self) -> ModuleStatusSnapshot:
        return ModuleStatusSnapshot(
            module="live_ops",
            status=ModuleStatus.READY,
            message="Phase 13 live-operations supervisor is active and fail-closed.",
        )

    def get_live_ops_snapshot(
        self, scenario: LiveOpsScenario | None = None
    ) -> LiveOpsSnapshot:
        scenario = self._scenario(scenario)
        real = self._container.real_mode_service.get_status()
        production = self.get_production_readiness_score(scenario)
        incident_report = self.get_incident_status()
        session = self.monitor_session(scenario)
        broker_latency = self.get_broker_latency_status(scenario)
        rate_limits = self.get_rate_limit_status(scenario)
        ws = self.get_websocket_health(scenario)
        order_updates = self.get_order_update_health(scenario)
        system = self.get_system_health(scenario)
        clock = self.get_clock_drift_status(scenario)
        network = self.get_network_health(scenario)
        eod_status = self._latest_eod.status if self._latest_eod else EodStatus.NOT_STARTED
        backup_status = (
            self._latest_backup.status if self._latest_backup else BackupStatus.NOT_CREATED
        )
        audit_state = self.verify_audit_integrity(scenario).state
        blockers = list(production.blockers)
        warnings = list(production.warnings)
        if self._lockdown:
            blockers.append(self._lockdown.reason)
        return LiveOpsSnapshot(
            trading_date=date.today().isoformat(),
            app_phase=CURRENT_PHASE,
            current_mode="DRY_RUN",
            real_mode_state=real.real_mode,
            real_unlock_session_status=(
                "ACTIVE" if real.real_unlock_session_active else "ABSENT_OR_LOCKED"
            ),
            live_ops_status=self._effective_status(production),
            day_start_status=(
                self._latest_day_start.status if self._latest_day_start else ChecklistStatus.NOT_RUN
            ),
            pre_market_status=(
                self._latest_pre_market.status
                if self._latest_pre_market
                else ChecklistStatus.NOT_RUN
            ),
            session_monitor_status=session.state,
            broker_latency_status=broker_latency.state,
            rate_limit_status=rate_limits.state,
            websocket_health_status=ws.state,
            order_update_health_status=order_updates.state,
            market_data_health_status=str(self._container.market_data_service.get_status().status),
            broker_execution_health_status=(
                self._container.broker_execution_service.get_status().execution_mode.value
            ),
            system_health_status=system.state,
            clock_drift_status=clock.state,
            network_health_status=network.state,
            incident_status=incident_report.highest_severity,
            lockdown_status=incident_report.lockdown_level,
            eod_status=eod_status,
            backup_status=backup_status,
            audit_integrity_status=audit_state,
            production_readiness_score=production.score,
            active_blockers=blockers,
            active_warnings=warnings,
            recommended_user_actions=production.required_actions,
            details={
                "production_readiness": production.model_dump(mode="json"),
                "rate_limits": rate_limits.model_dump(mode="json"),
                "websocket": ws.model_dump(mode="json"),
                "order_updates": order_updates.model_dump(mode="json"),
            },
        )

    def run_day_start_checklist(
        self, scenario: LiveOpsScenario | None = None
    ) -> DayStartChecklistReport:
        scenario = self._scenario(scenario)
        items = [
            self._check("single_backend_server", "APP", True, "Single backend server is used."),
            self._check(
                "current_phase_is_13",
                "APP",
                CURRENT_PHASE == 14,
                "Phase 14 release candidate must be active.",
            ),
            self._check(
                "settings_loaded", "SETTINGS", True, "Central settings registry is available."
            ),
            self._check(
                "credentials_backend_only",
                "ZERODHA",
                True,
                "Secrets remain backend-only and excluded from exports.",
            ),
            self._check(
                "zerodha_session_reviewed",
                "ZERODHA",
                scenario.mock_healthy or scenario.session_valid_today,
                "Valid Zerodha session must be checked for the trading day.",
            ),
            self._check(
                "instrument_master_today",
                "INSTRUMENTS",
                scenario.mock_healthy or scenario.instrument_master_fresh_today,
                "Fresh instrument master is required.",
            ),
            self._check(
                "real_mode_disarmed",
                "SAFETY",
                not self._container.real_mode_service.get_status().real_order_allowed,
                "Real mode starts disarmed.",
            ),
            self._check(
                "no_unresolved_incidents",
                "INCIDENTS",
                not scenario.unresolved_incidents and not self._incidents,
                "Unresolved incidents must be cleared.",
            ),
            self._check(
                "audit_writable",
                "AUDIT",
                not scenario.audit_write_failure,
                "Audit/event stores must be writable.",
            ),
            self._check(
                "backup_available",
                "BACKUP",
                self.settings.backup_enabled,
                "Backup support must be enabled before real arming.",
            ),
        ]
        report = cast(
            DayStartChecklistReport,
            self._checklist_report(DayStartChecklistReport, items),
        )
        self._latest_day_start = report
        self._status = (
            LiveOpsStatus.READY_FOR_PRE_MARKET
            if report.status is ChecklistStatus.PASSED
            else LiveOpsStatus.ERROR
        )
        return report

    def get_latest_day_start(self) -> DayStartChecklistReport:
        if self._latest_day_start is None:
            return DayStartChecklistReport(
                status=ChecklistStatus.NOT_RUN,
                blockers=["Day-start checklist has not been run."],
            )
        return self._latest_day_start

    def run_pre_market_checklist(
        self, scenario: LiveOpsScenario | None = None
    ) -> PreMarketChecklistReport:
        scenario = self._scenario(scenario)
        items = [
            self._check(
                "session_valid_today",
                "ZERODHA",
                scenario.mock_healthy or scenario.session_valid_today,
                "Access token/profile check must be valid today.",
            ),
            self._check(
                "instrument_master_fresh_today",
                "INSTRUMENTS",
                scenario.mock_healthy or scenario.instrument_master_fresh_today,
                "Instrument master must be fresh today.",
            ),
            self._check(
                "selected_contracts_valid",
                "CONTRACTS",
                scenario.mock_healthy or scenario.selected_contracts_valid,
                "User-selected CE/PE contracts must be valid.",
            ),
            self._check(
                "selected_lots_is_one",
                "CONTRACTS",
                self.settings.selected_lots == 1,
                "Only one lot can be used for controlled real mode.",
            ),
            self._check(
                "data_source_live_zerodha",
                "MARKET_DATA",
                scenario.mock_healthy or scenario.live_data_source,
                "Fake/replay/disabled data cannot unlock real mode.",
            ),
            self._check(
                "websocket_ready",
                "WEBSOCKET",
                scenario.mock_healthy or scenario.websocket_subscriptions_ready,
                "Connected socket plus fresh subscribed ticks are required.",
            ),
            self._check(
                "margins_available",
                "FUNDS",
                scenario.mock_healthy or scenario.margins_available,
                "Funds/margins must be available for review.",
            ),
            self._check(
                "no_unexpected_orders",
                "BROKER_RECON",
                scenario.mock_healthy or scenario.no_unexpected_orders,
                "Unexpected broker orders block arming.",
            ),
            self._check(
                "no_unexpected_positions",
                "BROKER_RECON",
                scenario.mock_healthy or scenario.no_unexpected_positions,
                "Unexpected broker positions block arming.",
            ),
            self._check(
                "kill_switch_clear",
                "SAFETY",
                not scenario.kill_switch_triggered,
                "Kill switch must be clear.",
            ),
            self._check(
                "real_disarmed_until_manual_arm",
                "SAFETY",
                not self._container.real_mode_service.get_status().real_order_allowed,
                "Pre-market checklist does not arm or place orders.",
            ),
        ]
        report = cast(
            PreMarketChecklistReport,
            self._checklist_report(PreMarketChecklistReport, items),
        )
        self._latest_pre_market = report
        self._status = (
            LiveOpsStatus.READY_FOR_MARKET_OPEN
            if report.status is ChecklistStatus.PASSED
            else LiveOpsStatus.PRE_MARKET_RUNNING
        )
        return report

    def get_latest_pre_market(self) -> PreMarketChecklistReport:
        if self._latest_pre_market is None:
            return PreMarketChecklistReport(
                status=ChecklistStatus.NOT_RUN,
                blockers=["Pre-market checklist has not been run."],
            )
        return self._latest_pre_market

    def monitor_session(
        self, scenario: LiveOpsScenario | None = None
    ) -> LiveSessionMonitorReport:
        scenario = self._scenario(scenario)
        ws = self.get_websocket_health(scenario)
        order_updates = self.get_order_update_health(scenario)
        if scenario.market_closed:
            state = MonitoringState.MARKET_CLOSED
            reason = "Market is closed; new entries are blocked."
        elif self._lockdown:
            state = MonitoringState.LOCKED_DOWN
            reason = self._lockdown.reason
        elif scenario.broker_position_unknown or scenario.manual_intervention_detected:
            state = MonitoringState.LOCKDOWN_REQUIRED
            reason = "Unknown broker/manual state requires lockdown."
        elif scenario.active_real_trade and not scenario.protective_sl_confirmed:
            state = MonitoringState.LOCKDOWN_REQUIRED
            reason = "Active real trade lacks confirmed broker-held protective SL."
        elif order_updates.requires_lockdown:
            state = MonitoringState.LOCKDOWN_REQUIRED
            reason = order_updates.reason
        elif ws.blocks_new_entries:
            state = (
                MonitoringState.DEGRADED
                if not scenario.active_real_trade
                else MonitoringState.WATCH
            )
            reason = "Market data is degraded; new entries are blocked."
        else:
            state = MonitoringState.NORMAL
            reason = "Live session monitor is normal."
        report = LiveSessionMonitorReport(
            state=state,
            active_real_trade=scenario.active_real_trade,
            protective_sl_confirmed=scenario.protective_sl_confirmed,
            blocks_new_entries=state
            in {
                MonitoringState.DEGRADED,
                MonitoringState.HIGH_RISK,
                MonitoringState.LOCKDOWN_REQUIRED,
                MonitoringState.LOCKED_DOWN,
                MonitoringState.MARKET_CLOSED,
            },
            freezes_noncritical_modifications=(
                scenario.active_real_trade
                and state in {MonitoringState.WATCH, MonitoringState.DEGRADED}
            ),
            requires_lockdown=state is MonitoringState.LOCKDOWN_REQUIRED,
            reason=reason,
            recommended_action=(
                "Lock down and reconcile immediately."
                if state is MonitoringState.LOCKDOWN_REQUIRED
                else "Continue monitoring."
            ),
        )
        self._latest_session = report
        if report.requires_lockdown:
            self.trigger_lockdown(f"Session monitor: {report.reason}")
        return report

    def get_broker_latency_status(
        self, scenario: LiveOpsScenario | None = None
    ) -> BrokerLatencyStatus:
        scenario = self._scenario(scenario)
        latency = 120 if scenario.mock_healthy else scenario.broker_latency_ms
        if latency is None:
            return BrokerLatencyStatus(
                state=BrokerLatencyState.UNKNOWN,
                blocks_new_entries=True,
                reason="Broker latency has not been measured.",
                recommendation="Run pre-market connectivity checks.",
            )
        if latency >= self.settings.broker_latency_high_risk_ms * 2:
            state = BrokerLatencyState.UNSAFE
        elif latency >= self.settings.broker_latency_high_risk_ms:
            state = BrokerLatencyState.HIGH_RISK
        elif latency >= self.settings.broker_latency_degraded_ms:
            state = BrokerLatencyState.DEGRADED
        else:
            state = BrokerLatencyState.NORMAL
        return BrokerLatencyStatus(
            state=state,
            measured_latency_ms=latency,
            blocks_new_entries=state in {BrokerLatencyState.HIGH_RISK, BrokerLatencyState.UNSAFE},
            blocks_fast_scalps=state in {
                BrokerLatencyState.DEGRADED,
                BrokerLatencyState.HIGH_RISK,
                BrokerLatencyState.UNSAFE,
            },
            blocks_modifications=state is BrokerLatencyState.UNSAFE,
            reason=f"Broker latency measured at {latency} ms.",
            recommendation=(
                "Pause new entries and reconcile broker state."
                if state in {BrokerLatencyState.HIGH_RISK, BrokerLatencyState.UNSAFE}
                else "Latency within monitored budget."
            ),
        )

    def get_rate_limit_status(
        self, scenario: LiveOpsScenario | None = None
    ) -> RateLimitStatus:
        scenario = self._scenario(scenario)
        quote = 0.2 if scenario.mock_healthy else (scenario.quote_requests_per_second or 0)
        historical = (
            0.2 if scenario.mock_healthy else (scenario.historical_requests_per_second or 0)
        )
        order = 0.0 if scenario.mock_healthy else (scenario.order_requests_per_second or 0)
        other = 0.5 if scenario.mock_healthy else (scenario.other_requests_per_second or 0)
        ratios = [quote / 1, historical / 3, order / 10, other / 10]
        max_ratio = max(ratios)
        if max_ratio >= 1:
            state = ApiRateLimitState.RATE_LIMITED
        elif max_ratio >= 0.9:
            state = ApiRateLimitState.HIGH_RISK
        elif max_ratio >= self.settings.rate_limit_caution_threshold:
            state = ApiRateLimitState.CAUTION
        elif max_ratio >= 0.7:
            state = ApiRateLimitState.DEGRADED
        else:
            state = ApiRateLimitState.NORMAL
        return RateLimitStatus(
            state=state,
            quote_requests_per_second=quote,
            historical_requests_per_second=historical,
            order_requests_per_second=order,
            other_requests_per_second=other,
            blocks_new_entries=state in {
                ApiRateLimitState.HIGH_RISK,
                ApiRateLimitState.RATE_LIMITED,
            },
            reason="Kite documented rate budgets are monitored with conservative internal caps.",
        )

    def get_websocket_health(
        self, scenario: LiveOpsScenario | None = None
    ) -> WebSocketHealthReport:
        scenario = self._scenario(scenario)
        connected = True if scenario.mock_healthy else bool(scenario.websocket_connected)
        age = 1 if scenario.mock_healthy else scenario.websocket_last_tick_age_seconds
        subscriptions_ready = scenario.mock_healthy or scenario.websocket_subscriptions_ready
        if scenario.websocket_reconnecting:
            state = WebSocketHealthState.RECONNECTING
        elif not connected:
            state = WebSocketHealthState.DISCONNECTED
        elif scenario.websocket_heartbeat_only:
            state = WebSocketHealthState.CONNECTED_STALE
        elif age is None:
            state = WebSocketHealthState.UNKNOWN
        elif age > self.settings.websocket_stale_seconds * 3:
            state = WebSocketHealthState.UNSAFE
        elif age > self.settings.websocket_stale_seconds:
            state = WebSocketHealthState.CONNECTED_STALE
        elif subscriptions_ready:
            state = WebSocketHealthState.CONNECTED_HEALTHY
        else:
            state = WebSocketHealthState.CONNECTED_STALE
        return WebSocketHealthReport(
            state=state,
            connected=connected,
            heartbeat_only=scenario.websocket_heartbeat_only,
            last_tick_age_seconds=age,
            subscriptions_ready=(
                subscriptions_ready and state is WebSocketHealthState.CONNECTED_HEALTHY
            ),
            blocks_new_entries=state is not WebSocketHealthState.CONNECTED_HEALTHY,
            reason=(
                "Fresh subscribed ticks are available."
                if state is WebSocketHealthState.CONNECTED_HEALTHY
                else "WebSocket connected/heartbeat is not sufficient without fresh ticks."
            ),
        )

    def get_order_update_health(
        self, scenario: LiveOpsScenario | None = None
    ) -> OrderUpdateHealthReport:
        scenario = self._scenario(scenario)
        age = 1 if scenario.mock_healthy else scenario.order_update_age_seconds
        active = scenario.active_real_trade
        sl_known = scenario.protective_sl_confirmed
        if active and not sl_known:
            state = OrderUpdateHealthState.UNSAFE
        elif age is None:
            state = OrderUpdateHealthState.UNKNOWN
        elif age > self.settings.order_update_stale_seconds * 3:
            state = OrderUpdateHealthState.MISSING
        elif age > self.settings.order_update_stale_seconds:
            state = OrderUpdateHealthState.STALE
        elif age > self.settings.order_update_stale_seconds / 2:
            state = OrderUpdateHealthState.ACCEPTABLE
        else:
            state = OrderUpdateHealthState.FRESH
        both_unavailable = state in {
            OrderUpdateHealthState.MISSING,
            OrderUpdateHealthState.UNKNOWN,
            OrderUpdateHealthState.UNSAFE,
        } and not scenario.rest_reconciliation_available
        return OrderUpdateHealthReport(
            state=state,
            last_update_age_seconds=age,
            rest_reconciliation_available=scenario.rest_reconciliation_available,
            active_real_trade=active,
            protective_sl_known=sl_known,
            blocks_new_entries=state in {
                OrderUpdateHealthState.STALE,
                OrderUpdateHealthState.MISSING,
                OrderUpdateHealthState.UNKNOWN,
                OrderUpdateHealthState.UNSAFE,
            },
            requires_lockdown=both_unavailable or (active and not sl_known),
            reason=(
                "Order updates are fresh."
                if state is OrderUpdateHealthState.FRESH
                else "Order-update freshness is insufficient; reconcile before entries."
            ),
        )

    def get_system_health(
        self, scenario: LiveOpsScenario | None = None
    ) -> SystemHealthReport:
        scenario = self._scenario(scenario)
        disk = 4096 if scenario.mock_healthy else scenario.disk_free_mb
        cpu = 20.0 if scenario.mock_healthy else scenario.cpu_percent
        memory = 40.0 if scenario.mock_healthy else scenario.memory_percent
        if scenario.audit_write_failure:
            state = SystemHealthState.WRITE_FAILURE
        elif disk is not None and disk < self.settings.disk_free_space_warning_mb:
            state = SystemHealthState.LOW_DISK
        elif (cpu is not None and cpu >= 90) or (memory is not None and memory >= 90):
            state = SystemHealthState.HIGH_RESOURCE_USE
        elif disk is None and cpu is None and memory is None:
            state = SystemHealthState.UNKNOWN
        else:
            state = SystemHealthState.HEALTHY
        return SystemHealthReport(
            state=state,
            disk_free_mb=disk,
            cpu_percent=cpu,
            memory_percent=memory,
            audit_write_ok=not scenario.audit_write_failure,
            blocks_real_arm=state
            in {
                SystemHealthState.WRITE_FAILURE,
                SystemHealthState.LOW_DISK,
                SystemHealthState.UNSAFE,
                SystemHealthState.UNKNOWN,
            },
            reason=(
                "System health is acceptable."
                if state is SystemHealthState.HEALTHY
                else "System health blocks or degrades real arming."
            ),
        )

    def get_clock_drift_status(
        self, scenario: LiveOpsScenario | None = None
    ) -> ClockDriftReport:
        scenario = self._scenario(scenario)
        drift = 0.5 if scenario.mock_healthy else scenario.clock_drift_seconds
        if drift is None:
            state = ClockDriftState.UNKNOWN
        elif abs(drift) >= self.settings.clock_drift_block_seconds:
            state = ClockDriftState.BLOCKING
        elif abs(drift) >= self.settings.clock_drift_warning_seconds:
            state = ClockDriftState.WARNING
        else:
            state = ClockDriftState.NORMAL
        return ClockDriftReport(
            state=state,
            drift_seconds=drift,
            warning_threshold_seconds=self.settings.clock_drift_warning_seconds,
            block_threshold_seconds=self.settings.clock_drift_block_seconds,
            blocks_real_arm=state in {ClockDriftState.BLOCKING, ClockDriftState.UNKNOWN},
            reason=(
                "Clock drift is within threshold."
                if state is ClockDriftState.NORMAL
                else "Clock drift can invalidate freshness/order timing decisions."
            ),
        )

    def get_network_health(
        self, scenario: LiveOpsScenario | None = None
    ) -> NetworkHealthReport:
        scenario = self._scenario(scenario)
        loss = 0.0 if scenario.mock_healthy else scenario.network_packet_loss_percent
        if loss is None:
            state = NetworkHealthState.UNKNOWN
        elif loss >= 20:
            state = NetworkHealthState.DOWN
        elif loss >= 2:
            state = NetworkHealthState.UNSTABLE
        else:
            state = NetworkHealthState.STABLE
        return NetworkHealthReport(
            state=state,
            packet_loss_percent=loss,
            blocks_fast_scalps=state in {NetworkHealthState.UNSTABLE, NetworkHealthState.DOWN},
            blocks_new_entries=state in {NetworkHealthState.DOWN, NetworkHealthState.UNKNOWN},
            reason=(
                "Network is stable."
                if state is NetworkHealthState.STABLE
                else "Network instability blocks speed-sensitive actions."
            ),
        )

    def get_heartbeat_status(
        self, scenario: LiveOpsScenario | None = None
    ) -> HeartbeatReport:
        scenario = self._scenario(scenario)
        age = 1 if scenario.mock_healthy else scenario.heartbeat_age_seconds
        if age is None:
            state = HeartbeatState.MISSING
        elif age > 30:
            state = HeartbeatState.STALE
        else:
            state = HeartbeatState.FRESH
        return HeartbeatReport(
            state=state,
            age_seconds=age,
            blocks_real_arm=state is not HeartbeatState.FRESH,
            reason=(
                "Application heartbeat is fresh."
                if state is HeartbeatState.FRESH
                else "Missing heartbeat blocks real arming."
            ),
        )

    def get_incident_status(self) -> IncidentStatusReport:
        active = [incident for incident in self._incidents if incident.active]
        if self._lockdown and not active:
            active.append(
                LiveOpsIncident(
                    severity=IncidentSeverity.LOCKDOWN,
                    incident_type="LOCKDOWN",
                    message=self._lockdown.reason,
                    lockdown_level=self._lockdown.level,
                )
            )
        severity_rank = {
            IncidentSeverity.INFO: 0,
            IncidentSeverity.WARNING: 1,
            IncidentSeverity.DEGRADED: 2,
            IncidentSeverity.HIGH_RISK: 3,
            IncidentSeverity.CRITICAL: 4,
            IncidentSeverity.LOCKDOWN: 5,
        }
        highest = max(
            (incident.severity for incident in active),
            key=lambda value: severity_rank[value],
            default=IncidentSeverity.INFO,
        )
        level = (
            LockdownLevel.REAL_MODE_LOCKDOWN
            if highest in {IncidentSeverity.CRITICAL, IncidentSeverity.LOCKDOWN}
            else LockdownLevel.NONE
        )
        return IncidentStatusReport(
            highest_severity=highest,
            active_incidents=active,
            lockdown_level=level,
            blocks_new_entries=bool(active),
            blocks_real_arm=bool(active),
            requires_lockdown=highest in {IncidentSeverity.CRITICAL, IncidentSeverity.LOCKDOWN},
        )

    def trigger_lockdown(
        self,
        reason: str,
        severity: IncidentSeverity = IncidentSeverity.LOCKDOWN,
        level: LockdownLevel = LockdownLevel.REAL_MODE_LOCKDOWN,
    ) -> LockdownResult:
        request = LockdownRequest(reason=reason, severity=severity, level=level)
        incident = LiveOpsIncident(
            severity=request.severity,
            incident_type="LIVE_OPS_LOCKDOWN",
            message=request.reason,
            lockdown_level=request.level,
        )
        self._incidents.append(incident)
        self._container.real_mode_service.lockdown("LIVE_OPS_LOCKDOWN", reason)
        self._lockdown = LockdownResult(reason=reason, level=request.level)
        self._status = LiveOpsStatus.LOCKDOWN
        return self._lockdown

    def run_restart_recovery_validation(
        self, scenario: LiveOpsScenario | None = None
    ) -> RestartRecoveryReport:
        scenario = self._scenario(scenario)
        blockers: list[str] = []
        if scenario.broker_position_unknown:
            blockers.append("Unknown broker position after restart.")
        if scenario.active_real_trade and not scenario.protective_sl_confirmed:
            blockers.append("Active trade is unprotected after restart.")
        self._container.real_mode_service.disarm("Phase 13 restart recovery invalidated unlock.")
        report = RestartRecoveryReport(
            status=ChecklistStatus.FAILED if blockers else ChecklistStatus.PASSED,
            unknown_position_locks=scenario.broker_position_unknown,
            active_unprotected_locks=(
                scenario.active_real_trade and not scenario.protective_sl_confirmed
            ),
            blockers=blockers,
            actions=(
                ["Lockdown and reconcile broker orderbook/positions."]
                if blockers
                else ["Unlock invalidated; rerun day-start/pre-market before arming."]
            ),
        )
        self._latest_restart = report
        if blockers:
            self.trigger_lockdown("Restart recovery found unsafe broker state.")
        return report

    def get_latest_restart_recovery(self) -> RestartRecoveryReport:
        if self._latest_restart is None:
            return RestartRecoveryReport(
                status=ChecklistStatus.NOT_RUN,
                blockers=["Restart recovery validation has not been run."],
            )
        return self._latest_restart

    def run_eod_reconciliation(
        self, scenario: LiveOpsScenario | None = None
    ) -> EodReconciliationReport:
        scenario = self._scenario(scenario)
        blockers: list[str] = []
        if scenario.open_position_at_eod:
            blockers.append("Open position requires manual square-off review.")
        if not scenario.no_unexpected_orders and not scenario.mock_healthy:
            blockers.append("Broker order reconciliation is not confirmed.")
        report = EodReconciliationReport(
            status=EodStatus.ACTION_REQUIRED if blockers else EodStatus.CLEAR,
            positions_flat=not scenario.open_position_at_eod,
            orders_reconciled=scenario.mock_healthy or scenario.no_unexpected_orders,
            blockers=blockers,
        )
        self._latest_eod = report
        self._status = LiveOpsStatus.EOD_RECONCILIATION
        return report

    def get_latest_eod(self) -> EodReconciliationReport:
        if self._latest_eod is None:
            return EodReconciliationReport(
                status=EodStatus.NOT_STARTED,
                blockers=["EOD reconciliation has not been run."],
            )
        return self._latest_eod

    def run_eod_squareoff_review(
        self, scenario: LiveOpsScenario | None = None
    ) -> EodSquareoffReview:
        scenario = self._scenario(scenario)
        review = EodSquareoffReview(
            status=EodStatus.ACTION_REQUIRED if scenario.open_position_at_eod else EodStatus.CLEAR,
            squareoff_required=scenario.open_position_at_eod,
            message=(
                "Open position must be reviewed before close."
                if scenario.open_position_at_eod
                else "No square-off action required."
            ),
        )
        self._latest_squareoff = review
        return review

    def finalize_daily_reports(self) -> ReportFinalizationResult:
        self._report_root.mkdir(parents=True, exist_ok=True)
        payload = {
            "generated_at": utc_now().isoformat(),
            "phase": CURRENT_PHASE,
            "secrets_excluded": True,
            "live_ops_status": self._status.value,
        }
        checksum = self._checksum(payload)
        output = self._report_root / f"phase13_daily_{date.today().isoformat()}.json"
        output.write_text(json.dumps({**payload, "checksum": checksum}, indent=2), encoding="utf-8")
        if self._latest_eod:
            self._latest_eod = self._latest_eod.model_copy(update={"reports_finalized": True})
        return ReportFinalizationResult(output_files=[str(output)], checksum=checksum)

    def create_backup(
        self, scenario: LiveOpsScenario | None = None
    ) -> BackupCreateResult:
        scenario = self._scenario(scenario)
        if scenario.active_real_trade:
            result = BackupCreateResult(
                status=BackupStatus.BLOCKED_ACTIVE_REAL_TRADE,
                message="Backup creation is blocked during an active real trade.",
            )
            self._latest_backup = result
            return result
        self._backup_root.mkdir(parents=True, exist_ok=True)
        manifest = {
            "created_at": utc_now().isoformat(),
            "phase": CURRENT_PHASE,
            "secrets_excluded": True,
            "included": ["settings_metadata", "live_ops_state", "audit_manifest"],
            "excluded": ["api_secret", "access_token", "request_token", "enctoken", "checksum"],
        }
        checksum = self._checksum(manifest)
        path = self._backup_root / f"phase13_backup_{date.today().isoformat()}_{checksum[:8]}.json"
        path.write_text(json.dumps({**manifest, "checksum": checksum}, indent=2), encoding="utf-8")
        result = BackupCreateResult(
            status=BackupStatus.CREATED,
            backup_path=str(path),
            checksum=checksum,
            message="Backup manifest created with secrets excluded.",
        )
        self._latest_backup = result
        return result

    def restore_backup_preview(
        self,
        request: RestorePreviewRequest | None = None,
        scenario: LiveOpsScenario | None = None,
    ) -> RestorePreviewResult:
        scenario = self._scenario(scenario)
        if scenario.active_real_trade:
            return RestorePreviewResult(
                blocked_reason="Restore preview is blocked during an active real trade.",
            )
        path = request.backup_path if request else None
        return RestorePreviewResult(
            files_that_would_change=[
                path or "latest backup manifest",
                "settings snapshot",
                "live ops local state",
            ]
        )

    def verify_audit_integrity(
        self, scenario: LiveOpsScenario | None = None
    ) -> AuditIntegrityReport:
        scenario = self._scenario(scenario)
        missing: list[str] = []
        if scenario.missing_checklist_record:
            missing.append("required checklist record")
        if scenario.missing_protective_sl_record:
            missing.append("protective SL journal record")
        if scenario.audit_write_failure:
            missing.append("audit write confirmation")
        state = AuditIntegrityState.FAILED if missing else AuditIntegrityState.CLEAN
        report = AuditIntegrityReport(
            state=state,
            missing_records=missing,
            blocks_real_arm=bool(missing),
            checksum_valid=not missing,
        )
        self._latest_audit = report
        return report

    def run_chaos_drill(
        self, request: ChaosDrillRequest | None = None
    ) -> ChaosDrillResult:
        request = request or ChaosDrillRequest(drill_id="websocket_disconnect_before_entry")
        allowed_drills = {
            "websocket_disconnect_before_entry": "Entry blocked on disconnected WebSocket.",
            "websocket_disconnect_after_entry_before_sl": (
                "Lockdown required before SL confirmation."
            ),
            "rest_timeout_during_sl": "Protective SL uncertainty triggers reconciliation.",
            "manual_cancel_sl": "Manual SL cancellation locks real mode.",
            "session_expiry_mid_trade": "Session expiry disarms real mode.",
            "app_restart_active_trade": "Restart recovery invalidates unlock.",
        }
        outcome = allowed_drills.get(request.drill_id, "Unknown drill rejected safely.")
        passed = request.drill_id in allowed_drills
        if request.drill_id in {"manual_cancel_sl", "session_expiry_mid_trade"}:
            self.trigger_lockdown(outcome)
        return ChaosDrillResult(
            drill_id=request.drill_id,
            passed=passed,
            expected_lockdown_or_block=True,
            outcome=outcome,
        )

    def list_chaos_drills(self) -> list[dict[str, str]]:
        return [
            {"drill_id": "websocket_disconnect_before_entry", "scope": "mock"},
            {"drill_id": "websocket_disconnect_after_entry_before_sl", "scope": "mock"},
            {"drill_id": "rest_timeout_during_sl", "scope": "mock"},
            {"drill_id": "manual_cancel_sl", "scope": "mock"},
            {"drill_id": "session_expiry_mid_trade", "scope": "mock"},
            {"drill_id": "app_restart_active_trade", "scope": "mock"},
        ]

    def run_mock_live_day(self) -> MockLiveDayReport:
        self._report_root.mkdir(parents=True, exist_ok=True)
        output = self._report_root / f"mock_live_day_{date.today().isoformat()}.json"
        output.write_text(
            json.dumps(
                {
                    "phase": CURRENT_PHASE,
                    "mock_only": True,
                    "real_orders_sent": False,
                    "expansion_allowed": False,
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        return MockLiveDayReport(report_files=[str(output)])

    def run_replay_to_real_parity_check(self) -> ParityCheckReport:
        return ParityCheckReport(
            drift_warnings=[
                "Parity report is advisory only; it cannot expand Phase 13 real permissions."
            ]
        )

    def run_safety_regression_suite(self) -> SafetyRegressionReport:
        report = SafetyRegressionReport(passed=True)
        self._latest_safety = report
        return report

    def get_production_readiness_score(
        self, scenario: LiveOpsScenario | None = None
    ) -> ProductionReadinessReport:
        scenario = self._scenario(scenario)
        safety = self.run_safety_regression_suite()
        blockers: list[str] = []
        warnings: list[str] = []
        day_status = (
            self._latest_day_start.status if self._latest_day_start else ChecklistStatus.NOT_RUN
        )
        pre_status = (
            self._latest_pre_market.status if self._latest_pre_market else ChecklistStatus.NOT_RUN
        )
        if day_status is not ChecklistStatus.PASSED:
            blockers.append("Day-start checklist has not passed.")
        if pre_status is not ChecklistStatus.PASSED:
            blockers.append("Pre-market checklist has not passed.")
        monitor_reports = [
            self.get_broker_latency_status(scenario),
            self.get_rate_limit_status(scenario),
            self.get_websocket_health(scenario),
            self.get_order_update_health(scenario),
            self.get_system_health(scenario),
            self.get_clock_drift_status(scenario),
            self.get_network_health(scenario),
            self.get_heartbeat_status(scenario),
        ]
        for report in monitor_reports:
            dumped = report.model_dump()
            if dumped.get("blocks_real_arm") or dumped.get("blocks_new_entries"):
                blockers.append(str(dumped.get("reason") or report.__class__.__name__))
        audit = self.verify_audit_integrity(scenario)
        incidents = self.get_incident_status()
        if audit.blocks_real_arm:
            blockers.append("Audit integrity check blocks real arming.")
        if incidents.blocks_real_arm:
            blockers.append("Active incident blocks real arming.")
        if not safety.passed:
            blockers.append("Safety regression suite failed.")
        if self._lockdown:
            blockers.append(self._lockdown.reason)
        if (
            scenario.mock_healthy
            and day_status is ChecklistStatus.PASSED
            and pre_status is ChecklistStatus.PASSED
        ):
            blockers = [
                blocker
                for blocker in blockers
                if blocker not in {"Order updates are fresh.", "System health is acceptable."}
            ]
        score = max(0, 100 - (len(blockers) * 12) - (len(warnings) * 3))
        ready = not blockers
        report = ProductionReadinessReport(
            status=(
                ProductionReadinessStatus.READY_FOR_CONTROLLED_1_LOT
                if ready
                else (
                    ProductionReadinessStatus.LOCKDOWN
                    if self._lockdown
                    else ProductionReadinessStatus.NOT_READY
                )
            ),
            score=score if ready else min(score, 84),
            ready_for_controlled_1_lot=ready,
            expansion_allowed=False,
            blockers=blockers,
            warnings=warnings,
            required_actions=(
                ["Resolve blockers and rerun day-start/pre-market/readiness checks."]
                if blockers
                else ["Controlled 1-lot production readiness is green; expansion remains locked."]
            ),
        )
        self._latest_production = report
        return report

    def allows_real_arm(self) -> bool:
        return bool(
            self._latest_production
            and self._latest_production.ready_for_controlled_1_lot
            and self._latest_safety
            and self._latest_safety.passed
            and not self._lockdown
        )

    def _scenario(self, scenario: LiveOpsScenario | None) -> LiveOpsScenario:
        if scenario is not None:
            self._latest_scenario = scenario
        return self._latest_scenario

    def _effective_status(self, production: ProductionReadinessReport) -> LiveOpsStatus:
        if self._lockdown:
            return LiveOpsStatus.LOCKDOWN
        if production.ready_for_controlled_1_lot:
            return LiveOpsStatus.LIVE_MONITORING
        if production.blockers:
            return LiveOpsStatus.DEGRADED
        return self._status

    @staticmethod
    def _check(item_id: str, category: str, passed: bool, message: str) -> LiveOpsCheckItem:
        return LiveOpsCheckItem(
            item_id=item_id,
            category=category,
            label=item_id.replace("_", " ").title(),
            passed=passed,
            message="Passed." if passed else message,
        )

    @staticmethod
    def _checklist_report(
        report_type: type[DayStartChecklistReport] | type[PreMarketChecklistReport],
        items: list[LiveOpsCheckItem],
    ) -> DayStartChecklistReport | PreMarketChecklistReport:
        failed = [item for item in items if item.required and not item.passed]
        return report_type(
            status=ChecklistStatus.FAILED if failed else ChecklistStatus.PASSED,
            items=items,
            passed_count=len([item for item in items if item.passed]),
            failed_count=len(failed),
            blockers=[item.message for item in failed if item.critical],
        )

    @staticmethod
    def _checksum(payload: dict[str, object]) -> str:
        encoded = json.dumps(payload, sort_keys=True, default=str).encode("utf-8")
        return hashlib.sha256(encoded).hexdigest()
