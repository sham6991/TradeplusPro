"""Phase 13 live-operations API routes."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter

from backend.api.dependencies import ServiceContainerDependency
from backend.contracts.live_ops import (
    ChaosDrillRequest,
    LiveOpsScenario,
    LockdownRequest,
    RestorePreviewRequest,
)
from backend.core.responses import ApiResponse

router = APIRouter(prefix="/api/live-ops")


def _ok(message: str, data: Any) -> ApiResponse:
    return ApiResponse(success=True, message=message, data=data)


@router.get("/status", response_model=ApiResponse)
def status(container: ServiceContainerDependency) -> ApiResponse:
    return _ok("Live operations snapshot.", container.live_ops_service.get_live_ops_snapshot())


@router.post("/day-start/run", response_model=ApiResponse)
def run_day_start(
    container: ServiceContainerDependency, scenario: LiveOpsScenario | None = None
) -> ApiResponse:
    return _ok(
        "Day-start checklist evaluated.",
        container.live_ops_service.run_day_start_checklist(scenario),
    )


@router.get("/day-start/latest", response_model=ApiResponse)
def latest_day_start(container: ServiceContainerDependency) -> ApiResponse:
    return _ok("Latest day-start checklist.", container.live_ops_service.get_latest_day_start())


@router.post("/pre-market/run", response_model=ApiResponse)
def run_pre_market(
    container: ServiceContainerDependency, scenario: LiveOpsScenario | None = None
) -> ApiResponse:
    return _ok(
        "Pre-market checklist evaluated.",
        container.live_ops_service.run_pre_market_checklist(scenario),
    )


@router.get("/pre-market/latest", response_model=ApiResponse)
def latest_pre_market(container: ServiceContainerDependency) -> ApiResponse:
    return _ok("Latest pre-market checklist.", container.live_ops_service.get_latest_pre_market())


@router.get("/session-monitor", response_model=ApiResponse)
def session_monitor(container: ServiceContainerDependency) -> ApiResponse:
    return _ok("Live session monitor.", container.live_ops_service.monitor_session())


@router.get("/broker-latency", response_model=ApiResponse)
def broker_latency(container: ServiceContainerDependency) -> ApiResponse:
    return _ok("Broker latency status.", container.live_ops_service.get_broker_latency_status())


@router.get("/rate-limits", response_model=ApiResponse)
def rate_limits(container: ServiceContainerDependency) -> ApiResponse:
    return _ok("API rate-limit status.", container.live_ops_service.get_rate_limit_status())


@router.get("/websocket-health", response_model=ApiResponse)
def websocket_health(container: ServiceContainerDependency) -> ApiResponse:
    return _ok("WebSocket health.", container.live_ops_service.get_websocket_health())


@router.get("/order-update-health", response_model=ApiResponse)
def order_update_health(container: ServiceContainerDependency) -> ApiResponse:
    return _ok("Order-update health.", container.live_ops_service.get_order_update_health())


@router.get("/system-health", response_model=ApiResponse)
def system_health(container: ServiceContainerDependency) -> ApiResponse:
    return _ok("System health.", container.live_ops_service.get_system_health())


@router.get("/clock-drift", response_model=ApiResponse)
def clock_drift(container: ServiceContainerDependency) -> ApiResponse:
    return _ok("Clock drift status.", container.live_ops_service.get_clock_drift_status())


@router.get("/network-health", response_model=ApiResponse)
def network_health(container: ServiceContainerDependency) -> ApiResponse:
    return _ok("Network health.", container.live_ops_service.get_network_health())


@router.get("/heartbeat", response_model=ApiResponse)
def heartbeat(container: ServiceContainerDependency) -> ApiResponse:
    return _ok("Application heartbeat.", container.live_ops_service.get_heartbeat_status())


@router.get("/incidents", response_model=ApiResponse)
def incidents(container: ServiceContainerDependency) -> ApiResponse:
    return _ok("Live-ops incidents.", container.live_ops_service.get_incident_status())


@router.post("/lockdown", response_model=ApiResponse)
def lockdown(request: LockdownRequest, container: ServiceContainerDependency) -> ApiResponse:
    return _ok(
        "Live-ops lockdown triggered.",
        container.live_ops_service.trigger_lockdown(
            request.reason,
            severity=request.severity,
            level=request.level,
        ),
    )


@router.post("/restart-recovery/validate", response_model=ApiResponse)
def restart_recovery(
    container: ServiceContainerDependency, scenario: LiveOpsScenario | None = None
) -> ApiResponse:
    return _ok(
        "Restart recovery validation evaluated.",
        container.live_ops_service.run_restart_recovery_validation(scenario),
    )


@router.get("/restart-recovery/latest", response_model=ApiResponse)
def latest_restart_recovery(container: ServiceContainerDependency) -> ApiResponse:
    return _ok(
        "Latest restart recovery validation.",
        container.live_ops_service.get_latest_restart_recovery(),
    )


@router.post("/eod/reconcile", response_model=ApiResponse)
def eod_reconcile(
    container: ServiceContainerDependency, scenario: LiveOpsScenario | None = None
) -> ApiResponse:
    return _ok(
        "EOD reconciliation evaluated.",
        container.live_ops_service.run_eod_reconciliation(scenario),
    )


@router.get("/eod/latest", response_model=ApiResponse)
def latest_eod(container: ServiceContainerDependency) -> ApiResponse:
    return _ok("Latest EOD reconciliation.", container.live_ops_service.get_latest_eod())


@router.post("/eod/squareoff-review", response_model=ApiResponse)
def squareoff_review(
    container: ServiceContainerDependency, scenario: LiveOpsScenario | None = None
) -> ApiResponse:
    return _ok(
        "EOD square-off review evaluated.",
        container.live_ops_service.run_eod_squareoff_review(scenario),
    )


@router.post("/reports/finalize", response_model=ApiResponse)
def finalize_reports(container: ServiceContainerDependency) -> ApiResponse:
    return _ok("Daily reports finalized.", container.live_ops_service.finalize_daily_reports())


@router.post("/backup/create", response_model=ApiResponse)
def create_backup(
    container: ServiceContainerDependency, scenario: LiveOpsScenario | None = None
) -> ApiResponse:
    return _ok("Backup creation evaluated.", container.live_ops_service.create_backup(scenario))


@router.post("/backup/restore-preview", response_model=ApiResponse)
def restore_preview(
    container: ServiceContainerDependency, request: RestorePreviewRequest | None = None
) -> ApiResponse:
    return _ok(
        "Restore preview generated.",
        container.live_ops_service.restore_backup_preview(request),
    )


@router.post("/audit/integrity-check", response_model=ApiResponse)
def audit_integrity(
    container: ServiceContainerDependency, scenario: LiveOpsScenario | None = None
) -> ApiResponse:
    return _ok(
        "Audit integrity evaluated.",
        container.live_ops_service.verify_audit_integrity(scenario),
    )


@router.post("/chaos/run", response_model=ApiResponse)
def chaos_run(
    container: ServiceContainerDependency, request: ChaosDrillRequest | None = None
) -> ApiResponse:
    return _ok("Chaos drill completed.", container.live_ops_service.run_chaos_drill(request))


@router.get("/chaos/drills", response_model=ApiResponse)
def chaos_drills(container: ServiceContainerDependency) -> ApiResponse:
    return _ok("Available mock chaos drills.", container.live_ops_service.list_chaos_drills())


@router.post("/mock-live-day/run", response_model=ApiResponse)
def mock_live_day(container: ServiceContainerDependency) -> ApiResponse:
    return _ok("Mock live trading day completed.", container.live_ops_service.run_mock_live_day())


@router.get("/production-readiness", response_model=ApiResponse)
def production_readiness(container: ServiceContainerDependency) -> ApiResponse:
    return _ok(
        "Production readiness score.",
        container.live_ops_service.get_production_readiness_score(),
    )


@router.get("/parity", response_model=ApiResponse)
def parity(container: ServiceContainerDependency) -> ApiResponse:
    return _ok(
        "Replay-to-real parity check.",
        container.live_ops_service.run_replay_to_real_parity_check(),
    )


@router.get("/safety-regression", response_model=ApiResponse)
def safety_regression(container: ServiceContainerDependency) -> ApiResponse:
    return _ok(
        "Safety regression suite.",
        container.live_ops_service.run_safety_regression_suite(),
    )
