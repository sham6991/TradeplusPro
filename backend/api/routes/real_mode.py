"""Phase 12 controlled real-mode API routes."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel

from backend.api.dependencies import ServiceContainerDependency
from backend.contracts.real_mode import (
    RealGateAction,
    RealOrderActionRequest,
    RealReadinessRunRequest,
    RealRiskConfirmationRequest,
)
from backend.core.responses import ApiResponse

router = APIRouter(prefix="/api/real-mode")


class DisarmRequest(BaseModel):
    reason: str = "User disarmed real mode."


class ReconcileRequest(BaseModel):
    mismatch: bool = False


class LockdownRequest(BaseModel):
    incident_type: str = "USER_REQUESTED_LOCKDOWN"
    message: str = "User requested real-mode lockdown."


def _ok(message: str, data: Any) -> ApiResponse:
    return ApiResponse(success=True, message=message, data=data)


def _fail(message: str, code: str = "REAL_MODE_BLOCKED") -> ApiResponse:
    return ApiResponse(success=False, message=message, error_code=code)


@router.get("/status", response_model=ApiResponse)
def status(container: ServiceContainerDependency) -> ApiResponse:
    return _ok("Real-mode status.", container.real_mode_service.get_status())


@router.get("/readiness", response_model=ApiResponse)
def readiness(container: ServiceContainerDependency) -> ApiResponse:
    return _ok("Latest real-mode readiness.", container.real_mode_service.get_readiness())


@router.post("/readiness/run", response_model=ApiResponse)
def run_readiness(
    request: RealReadinessRunRequest, container: ServiceContainerDependency
) -> ApiResponse:
    return _ok(
        "Final real-mode readiness evaluated.",
        container.real_mode_service.run_readiness(request),
    )


@router.post("/confirm-risk", response_model=ApiResponse)
def confirm_risk(
    request: RealRiskConfirmationRequest, container: ServiceContainerDependency
) -> ApiResponse:
    result = container.real_mode_service.confirm_risk(request)
    return ApiResponse(
        success=result.accepted,
        message=result.message,
        data=result,
        error_code=None if result.accepted else "REAL_RISK_CONFIRMATION_REJECTED",
    )


@router.post("/arm", response_model=ApiResponse)
def arm(container: ServiceContainerDependency) -> ApiResponse:
    try:
        return _ok("Controlled 1-lot real mode armed.", container.real_mode_service.arm())
    except ValueError as exc:
        return _fail(str(exc), "REAL_ARMING_BLOCKED")


@router.post("/disarm", response_model=ApiResponse)
def disarm(request: DisarmRequest, container: ServiceContainerDependency) -> ApiResponse:
    return _ok("Real mode disarmed.", container.real_mode_service.disarm(request.reason))


@router.get("/unlock-session", response_model=ApiResponse)
def unlock_session(container: ServiceContainerDependency) -> ApiResponse:
    return _ok("Real unlock session.", container.real_mode_service.get_unlock_session())


@router.post("/gate-token/{action}", response_model=ApiResponse)
def gate_token(
    action: RealGateAction,
    request: RealOrderActionRequest,
    container: ServiceContainerDependency,
) -> ApiResponse:
    try:
        return _ok(
            "Fresh real execution gate token.",
            container.real_mode_service.require_fresh_gate_token(action, request),
        )
    except ValueError as exc:
        return _fail(str(exc), "REAL_GATE_TOKEN_BLOCKED")


@router.post("/entry", response_model=ApiResponse)
def entry(request: RealOrderActionRequest, container: ServiceContainerDependency) -> ApiResponse:
    try:
        result = container.real_mode_service.place_entry(request)
        return ApiResponse(
            success=result.accepted_by_adapter,
            message=result.status_message,
            data=result,
            error_code=None if result.accepted_by_adapter else result.rejection_category,
        )
    except ValueError as exc:
        return _fail(str(exc), "REAL_ENTRY_BLOCKED")


@router.post("/protective-sl", response_model=ApiResponse)
def protective_sl(
    request: RealOrderActionRequest, container: ServiceContainerDependency
) -> ApiResponse:
    try:
        result = container.real_mode_service.place_protective_sl(request)
        return ApiResponse(
            success=result.accepted_by_adapter,
            message=result.status_message,
            data=result,
            error_code=None if result.accepted_by_adapter else result.rejection_category,
        )
    except ValueError as exc:
        return _fail(str(exc), "REAL_PROTECTIVE_SL_BLOCKED")


@router.post("/exit", response_model=ApiResponse)
def exit_trade(
    request: RealOrderActionRequest, container: ServiceContainerDependency
) -> ApiResponse:
    try:
        result = container.real_mode_service.place_exit(request)
        return ApiResponse(
            success=result.accepted_by_adapter,
            message=result.status_message,
            data=result,
        )
    except ValueError as exc:
        return _fail(str(exc), "REAL_EXIT_BLOCKED")


@router.post("/emergency-exit", response_model=ApiResponse)
def emergency_exit(
    request: RealOrderActionRequest, container: ServiceContainerDependency
) -> ApiResponse:
    try:
        result = container.real_mode_service.place_emergency_exit(request)
        return ApiResponse(
            success=result.accepted_by_adapter,
            message=result.status_message,
            data=result,
        )
    except ValueError as exc:
        return _fail(str(exc), "REAL_EMERGENCY_EXIT_BLOCKED")


@router.post("/modify", response_model=ApiResponse)
def modify(request: RealOrderActionRequest, container: ServiceContainerDependency) -> ApiResponse:
    try:
        result = container.real_mode_service.modify(request)
        return ApiResponse(
            success=result.accepted_by_adapter,
            message=result.status_message,
            data=result,
        )
    except ValueError as exc:
        return _fail(str(exc), "REAL_MODIFY_BLOCKED")


@router.post("/cancel", response_model=ApiResponse)
def cancel(request: RealOrderActionRequest, container: ServiceContainerDependency) -> ApiResponse:
    try:
        result = container.real_mode_service.cancel(request)
        return ApiResponse(
            success=result.accepted_by_adapter,
            message=result.status_message,
            data=result,
        )
    except ValueError as exc:
        return _fail(str(exc), "REAL_CANCEL_BLOCKED")


@router.get("/trades", response_model=ApiResponse)
def trades(container: ServiceContainerDependency) -> ApiResponse:
    return _ok("Real trade journal.", container.real_mode_service.list_trades())


@router.get("/orders", response_model=ApiResponse)
def orders(container: ServiceContainerDependency) -> ApiResponse:
    return _ok("Real-mode orders.", container.real_mode_service.list_orders())


@router.get("/events", response_model=ApiResponse)
def events(container: ServiceContainerDependency) -> ApiResponse:
    return _ok("Real-mode events.", container.real_mode_service.list_events())


@router.get("/incidents", response_model=ApiResponse)
def incidents(container: ServiceContainerDependency) -> ApiResponse:
    return _ok("Real-mode incidents.", container.real_mode_service.list_incidents())


@router.post("/reconcile", response_model=ApiResponse)
def reconcile(request: ReconcileRequest, container: ServiceContainerDependency) -> ApiResponse:
    return _ok(
        "Real-mode reconciliation completed.",
        container.real_mode_service.reconcile(request.mismatch),
    )


@router.get("/reconciliation/latest", response_model=ApiResponse)
def latest_reconciliation(container: ServiceContainerDependency) -> ApiResponse:
    return _ok(
        "Latest real-mode reconciliation.",
        container.real_mode_service.latest_reconciliation(),
    )


@router.post("/lockdown", response_model=ApiResponse)
def lockdown(request: LockdownRequest, container: ServiceContainerDependency) -> ApiResponse:
    return _ok(
        "Real mode locked down.",
        container.real_mode_service.lockdown(request.incident_type, request.message),
    )


@router.post("/export", response_model=ApiResponse)
def export(container: ServiceContainerDependency) -> ApiResponse:
    return _ok("Real-mode export bundle.", container.real_mode_service.export())
