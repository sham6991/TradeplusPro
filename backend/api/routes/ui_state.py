"""Phase 12 UI Control Room snapshot endpoints."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter

from backend.api.dependencies import ServiceContainerDependency
from backend.core.responses import ApiResponse

router = APIRouter(prefix="/api/ui")


def _ok(message: str, data: Any) -> ApiResponse:
    return ApiResponse(success=True, message=message, data=data)


@router.get("/app-shell", response_model=ApiResponse)
def app_shell(container: ServiceContainerDependency) -> ApiResponse:
    return _ok("UI app shell snapshot.", container.ui_state_service.get_app_shell_snapshot())


@router.get("/dashboard", response_model=ApiResponse)
def dashboard(container: ServiceContainerDependency) -> ApiResponse:
    return _ok(
        "Control room dashboard snapshot.",
        container.ui_state_service.get_control_room_snapshot(),
    )


@router.get("/alerts", response_model=ApiResponse)
def alerts(container: ServiceContainerDependency) -> ApiResponse:
    return _ok("Active UI alerts.", container.ui_state_service.get_alerts())


@router.get("/navigation", response_model=ApiResponse)
def navigation(container: ServiceContainerDependency) -> ApiResponse:
    return _ok("UI navigation.", container.ui_state_service.get_ui_navigation())


@router.get("/top-status", response_model=ApiResponse)
def top_status(container: ServiceContainerDependency) -> ApiResponse:
    return _ok("Top status bar.", container.ui_state_service.get_top_status())


@router.get("/bottom-status", response_model=ApiResponse)
def bottom_status(container: ServiceContainerDependency) -> ApiResponse:
    return _ok("Bottom status bar.", container.ui_state_service.get_bottom_status())


@router.get("/right-panel", response_model=ApiResponse)
def right_panel(container: ServiceContainerDependency) -> ApiResponse:
    return _ok("Right panel snapshot.", container.ui_state_service.get_right_panel_snapshot())


@router.get("/safety-checklist", response_model=ApiResponse)
def safety_checklist(container: ServiceContainerDependency) -> ApiResponse:
    return _ok("UI safety checklist.", container.ui_state_service.get_safety_checklist())


@router.get("/real-mode-readiness", response_model=ApiResponse)
def real_mode_readiness(container: ServiceContainerDependency) -> ApiResponse:
    return _ok("Real-mode readiness review.", container.ui_state_service.get_real_mode_readiness())


@router.get("/reports", response_model=ApiResponse)
def reports(container: ServiceContainerDependency) -> ApiResponse:
    return _ok("Report files.", container.ui_state_service.get_report_files())


@router.get("/frontend-config", response_model=ApiResponse)
def frontend_config(container: ServiceContainerDependency) -> ApiResponse:
    return _ok("Safe frontend config.", container.ui_state_service.get_frontend_config())


@router.get("/actions", response_model=ApiResponse)
def actions(container: ServiceContainerDependency) -> ApiResponse:
    return _ok("Safe UI action catalog.", container.ui_state_service.get_safe_action_catalog())
