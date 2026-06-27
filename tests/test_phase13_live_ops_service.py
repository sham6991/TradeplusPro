from __future__ import annotations

from app.settings import Settings
from backend.contracts.live_ops import (
    ApiRateLimitState,
    AuditIntegrityState,
    BackupStatus,
    BrokerLatencyState,
    ChecklistStatus,
    ClockDriftState,
    EodStatus,
    HeartbeatState,
    IncidentSeverity,
    LiveOpsScenario,
    MonitoringState,
    NetworkHealthState,
    OrderUpdateHealthState,
    ProductionReadinessStatus,
    SystemHealthState,
    WebSocketHealthState,
)
from backend.core.service_container import ServiceContainer


def _service() -> ServiceContainer:
    return ServiceContainer(Settings())


def test_day_start_and_pre_market_fail_closed_and_send_no_orders() -> None:
    container = _service()
    live_ops = container.live_ops_service

    day = live_ops.run_day_start_checklist(LiveOpsScenario())
    pre = live_ops.run_pre_market_checklist(LiveOpsScenario())

    assert day.status is ChecklistStatus.FAILED
    assert pre.status is ChecklistStatus.FAILED
    assert day.no_orders_sent is True
    assert pre.no_auto_arm is True
    assert container.real_mode_service.get_status().real_order_allowed is False


def test_healthy_mock_day_start_pre_market_and_production_readiness() -> None:
    container = _service()
    scenario = LiveOpsScenario(mock_healthy=True)

    assert (
        container.live_ops_service.run_day_start_checklist(scenario).status
        is ChecklistStatus.PASSED
    )
    assert (
        container.live_ops_service.run_pre_market_checklist(scenario).status
        is ChecklistStatus.PASSED
    )
    readiness = container.live_ops_service.get_production_readiness_score(scenario)

    assert readiness.status is ProductionReadinessStatus.READY_FOR_CONTROLLED_1_LOT
    assert readiness.ready_for_controlled_1_lot is True
    assert readiness.expansion_allowed is False
    assert container.live_ops_service.allows_real_arm() is True


def test_broker_latency_rate_limit_and_websocket_monitors_block_unsafe_entries() -> None:
    live_ops = _service().live_ops_service

    latency = live_ops.get_broker_latency_status(LiveOpsScenario(broker_latency_ms=5000))
    rate = live_ops.get_rate_limit_status(LiveOpsScenario(quote_requests_per_second=1.2))
    websocket = live_ops.get_websocket_health(
        LiveOpsScenario(
            websocket_connected=True,
            websocket_last_tick_age_seconds=60,
            websocket_subscriptions_ready=True,
        )
    )

    assert latency.state is BrokerLatencyState.UNSAFE
    assert latency.blocks_new_entries is True
    assert rate.state is ApiRateLimitState.RATE_LIMITED
    assert rate.blocks_new_entries is True
    assert websocket.state is WebSocketHealthState.UNSAFE
    assert websocket.blocks_new_entries is True


def test_websocket_heartbeat_is_not_market_data() -> None:
    report = _service().live_ops_service.get_websocket_health(
        LiveOpsScenario(
            websocket_connected=True,
            websocket_heartbeat_only=True,
            websocket_last_tick_age_seconds=1,
            websocket_subscriptions_ready=True,
        )
    )

    assert report.state is WebSocketHealthState.CONNECTED_STALE
    assert report.blocks_new_entries is True
    assert "not sufficient" in report.reason


def test_order_update_stale_missing_sl_and_rest_unavailable_require_lockdown() -> None:
    live_ops = _service().live_ops_service

    stale = live_ops.get_order_update_health(LiveOpsScenario(order_update_age_seconds=100))
    unsafe = live_ops.get_order_update_health(
        LiveOpsScenario(
            active_real_trade=True,
            protective_sl_confirmed=False,
            rest_reconciliation_available=False,
        )
    )

    assert stale.state is OrderUpdateHealthState.MISSING
    assert stale.blocks_new_entries is True
    assert unsafe.state is OrderUpdateHealthState.UNSAFE
    assert unsafe.requires_lockdown is True


def test_system_clock_network_and_heartbeat_monitors_are_fail_closed() -> None:
    live_ops = _service().live_ops_service

    system = live_ops.get_system_health(LiveOpsScenario(audit_write_failure=True))
    clock = live_ops.get_clock_drift_status(LiveOpsScenario(clock_drift_seconds=5.5))
    network = live_ops.get_network_health(LiveOpsScenario(network_packet_loss_percent=25))
    heartbeat = live_ops.get_heartbeat_status(LiveOpsScenario())

    assert system.state is SystemHealthState.WRITE_FAILURE
    assert system.blocks_real_arm is True
    assert clock.state is ClockDriftState.BLOCKING
    assert clock.blocks_real_arm is True
    assert network.state is NetworkHealthState.DOWN
    assert network.blocks_new_entries is True
    assert heartbeat.state is HeartbeatState.MISSING
    assert heartbeat.blocks_real_arm is True


def test_session_monitor_locks_unknown_manual_or_unprotected_state() -> None:
    container = _service()
    report = container.live_ops_service.monitor_session(
        LiveOpsScenario(active_real_trade=True, protective_sl_confirmed=False)
    )

    assert report.state is MonitoringState.LOCKDOWN_REQUIRED
    assert report.requires_lockdown is True
    assert (
        container.live_ops_service.get_incident_status().highest_severity
        is IncidentSeverity.LOCKDOWN
    )
    assert container.real_mode_service.get_status().real_order_allowed is False


def test_restart_recovery_invalidates_unlock_and_locks_unknown_position() -> None:
    container = _service()
    report = container.live_ops_service.run_restart_recovery_validation(
        LiveOpsScenario(broker_position_unknown=True)
    )

    assert report.unlock_invalidated is True
    assert report.status is ChecklistStatus.FAILED
    assert report.unknown_position_locks is True
    assert container.real_mode_service.get_status().real_order_allowed is False


def test_eod_reconciliation_squareoff_reports_and_backup_restore_are_safe() -> None:
    live_ops = _service().live_ops_service

    eod = live_ops.run_eod_reconciliation(LiveOpsScenario(open_position_at_eod=True))
    squareoff = live_ops.run_eod_squareoff_review(LiveOpsScenario(open_position_at_eod=True))
    finalized = live_ops.finalize_daily_reports()
    blocked_backup = live_ops.create_backup(LiveOpsScenario(active_real_trade=True))
    backup = live_ops.create_backup(LiveOpsScenario())
    preview = live_ops.restore_backup_preview()

    assert eod.status is EodStatus.ACTION_REQUIRED
    assert eod.new_entries_blocked is True
    assert squareoff.squareoff_required is True
    assert finalized.secrets_excluded is True
    assert blocked_backup.status is BackupStatus.BLOCKED_ACTIVE_REAL_TRADE
    assert backup.status is BackupStatus.CREATED
    assert backup.secrets_excluded is True
    assert preview.apply_performed is False


def test_audit_integrity_catches_missing_checklist_and_sl_records() -> None:
    report = _service().live_ops_service.verify_audit_integrity(
        LiveOpsScenario(missing_checklist_record=True, missing_protective_sl_record=True)
    )

    assert report.state is AuditIntegrityState.FAILED
    assert report.blocks_real_arm is True
    assert "protective SL journal record" in report.missing_records


def test_chaos_mock_live_day_parity_and_safety_regression_do_not_expand_real_mode() -> None:
    live_ops = _service().live_ops_service

    chaos = live_ops.run_chaos_drill()
    mock_day = live_ops.run_mock_live_day()
    parity = live_ops.run_replay_to_real_parity_check()
    safety = live_ops.run_safety_regression_suite()

    assert chaos.mock_only is True
    assert chaos.real_orders_sent is False
    assert mock_day.real_orders_sent is False
    assert parity.expansion_allowed is False
    assert safety.passed is True
    assert safety.market_orders_blocked is True
    assert safety.sl_m_blocked is True
    assert safety.one_lot_only is True
    assert safety.expansion_allowed is False
