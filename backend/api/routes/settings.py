"""Phase 10 settings governance API."""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Query

from backend.api.dependencies import ServiceContainerDependency
from backend.contracts.settings import (
    BulkSettingChangeRequest,
    CustomProfileSaveRequest,
    ModeSwitchRequest,
    ProfileLoadRequest,
    SettingChangeRequest,
    SettingsExportOptions,
    SettingsImportApplyRequest,
    SettingsResetRequest,
    WizardStepCompleteRequest,
)
from backend.core.enums import AppMode
from backend.core.responses import ApiResponse

router = APIRouter(prefix="/api/settings")


def _ok(message: str, data: Any, warnings: list[str] | None = None) -> ApiResponse:
    return ApiResponse(success=True, message=message, data=data, warnings=warnings or [])


def _blocked(message: str, data: Any, warnings: list[str] | None = None) -> ApiResponse:
    return ApiResponse(
        success=False,
        message=message,
        data=data,
        warnings=warnings or [],
        error_code="SETTINGS_GOVERNANCE_BLOCKED",
    )


@router.get("/registry", response_model=ApiResponse)
def registry(container: ServiceContainerDependency) -> ApiResponse:
    return _ok("Settings registry snapshot.", container.settings_service.get_registry())


@router.get("", response_model=ApiResponse)
def list_settings(
    container: ServiceContainerDependency,
    view: Annotated[str | None, Query()] = None,
    mode: Annotated[AppMode | None, Query()] = None,
    include_advanced: Annotated[bool, Query()] = False,
    include_dangerous: Annotated[bool, Query()] = False,
) -> ApiResponse:
    entries = container.settings_service.list_settings(
        view=view,
        mode=mode,
        include_advanced=include_advanced,
        include_dangerous=include_dangerous,
    )
    return _ok("Settings registry.", [entry.model_dump(mode="json") for entry in entries])


@router.get("/all", response_model=ApiResponse)
def all_settings(container: ServiceContainerDependency) -> ApiResponse:
    entries = container.settings_service.list_settings(
        view="all", include_advanced=True, include_dangerous=True
    )
    return _ok("All settings including dangerous metadata.", entries)


@router.post("/bulk", response_model=ApiResponse)
def bulk_update(
    request: BulkSettingChangeRequest, container: ServiceContainerDependency
) -> ApiResponse:
    results = container.settings_service.bulk_update(request)
    success = all(result.success for result in results)
    return (
        _ok("Bulk settings update applied.", results)
        if success
        else _blocked("One or more settings were blocked.", results)
    )


@router.post("/validate", response_model=ApiResponse)
def validate(payload: dict[str, Any], container: ServiceContainerDependency) -> ApiResponse:
    key = str(payload.get("setting_key", ""))
    value = payload.get("value")
    result = container.settings_service.validate_setting_change(key, value)
    return (
        _ok("Setting validation result.", result)
        if result.valid
        else _blocked("Invalid setting.", result)
    )


@router.get("/mode/{mode}", response_model=ApiResponse)
def mode_settings(
    mode: AppMode,
    container: ServiceContainerDependency,
    view: Annotated[str | None, Query()] = "basic",
    include_dangerous: Annotated[bool, Query()] = False,
) -> ApiResponse:
    return _ok(
        f"Mode-aware settings for {mode.value}.",
        container.settings_service.filter_by_mode(
            mode, view=view, include_dangerous=include_dangerous
        ),
    )


@router.post("/mode/switch", response_model=ApiResponse)
def switch_mode(request: ModeSwitchRequest, container: ServiceContainerDependency) -> ApiResponse:
    result = container.settings_service.request_mode_switch(request.mode)
    return (
        _ok("Mode switch accepted.", result)
        if result.allowed
        else _blocked("Mode switch blocked.", result)
    )


@router.get("/review/{mode}", response_model=ApiResponse)
def review(mode: AppMode, container: ServiceContainerDependency) -> ApiResponse:
    return _ok(
        f"Mode readiness review for {mode.value}.", container.settings_service.get_mode_review(mode)
    )


@router.get("/search", response_model=ApiResponse)
def search(
    container: ServiceContainerDependency,
    q: Annotated[str, Query()] = "",
    expert_mode: Annotated[bool, Query()] = False,
) -> ApiResponse:
    return _ok(
        "Settings search results.",
        container.settings_service.search_settings(q, include_dangerous=expert_mode),
    )


@router.get("/audit", response_model=ApiResponse)
def audit(container: ServiceContainerDependency) -> ApiResponse:
    return _ok("Settings audit log.", container.settings_service.get_audit_log())


@router.post("/reset", response_model=ApiResponse)
def reset(request: SettingsResetRequest, container: ServiceContainerDependency) -> ApiResponse:
    result = container.settings_service.reset_settings(request)
    return (
        _ok("Settings reset applied.", result)
        if result.success
        else _blocked("Settings reset blocked.", result)
    )


@router.get("/dangerous", response_model=ApiResponse)
def dangerous(
    container: ServiceContainerDependency,
    expert_mode: Annotated[bool, Query()] = False,
) -> ApiResponse:
    return _ok(
        "Dangerous settings metadata.",
        container.settings_service.get_dangerous_settings(expert_mode=expert_mode),
    )


@router.post("/dangerous/{setting_key}", response_model=ApiResponse)
def dangerous_change(
    setting_key: str, request: SettingChangeRequest, container: ServiceContainerDependency
) -> ApiResponse:
    result = container.settings_service.attempt_dangerous_change(
        setting_key, request.value, request.confirmation, request.reason
    )
    return (
        _ok("Dangerous setting updated.", result)
        if result.success
        else _blocked("Dangerous setting blocked.", result)
    )


@router.get("/export/preview", response_model=ApiResponse)
def export_preview(container: ServiceContainerDependency) -> ApiResponse:
    return _ok("Settings export preview.", container.settings_service.export_settings())


@router.post("/export", response_model=ApiResponse)
def export_settings(
    options: SettingsExportOptions, container: ServiceContainerDependency
) -> ApiResponse:
    return _ok("Settings export prepared.", container.settings_service.export_settings(options))


@router.post("/import/preview", response_model=ApiResponse)
def import_preview(payload: dict[str, Any], container: ServiceContainerDependency) -> ApiResponse:
    preview = container.settings_service.import_preview(payload)
    return (
        _ok("Import preview prepared.", preview)
        if preview.valid
        else _blocked("Import preview has blockers.", preview)
    )


@router.post("/import/apply", response_model=ApiResponse)
def import_apply(
    request: SettingsImportApplyRequest, container: ServiceContainerDependency
) -> ApiResponse:
    preview = container.settings_service.import_apply(request)
    return (
        _ok("Import applied.", preview) if preview.valid else _blocked("Import blocked.", preview)
    )


@router.get("/wizard/status", response_model=ApiResponse)
def wizard_status(
    container: ServiceContainerDependency,
    mode: Annotated[AppMode | None, Query()] = None,
) -> ApiResponse:
    return _ok("Setup wizard status.", container.settings_service.get_wizard_status(mode))


@router.get("/wizard/steps", response_model=ApiResponse)
def wizard_steps(
    container: ServiceContainerDependency,
    mode: Annotated[AppMode | None, Query()] = None,
) -> ApiResponse:
    return _ok("Setup wizard steps.", container.settings_service.get_wizard_steps(mode))


@router.post("/wizard/step/{step_id}/complete", response_model=ApiResponse)
def wizard_complete(
    step_id: str,
    request: WizardStepCompleteRequest,
    container: ServiceContainerDependency,
    mode: Annotated[AppMode | None, Query()] = None,
) -> ApiResponse:
    try:
        result = container.settings_service.complete_wizard_step(step_id, request.inputs, mode)
        return _ok("Wizard step completed.", result)
    except ValueError as exc:
        return _blocked(str(exc), {"step_id": step_id})


@router.post("/wizard/select-mode", response_model=ApiResponse)
def wizard_select_mode(
    request: ModeSwitchRequest, container: ServiceContainerDependency
) -> ApiResponse:
    result = container.settings_service.request_mode_switch(request.mode)
    return (
        _ok("Wizard mode selected.", result)
        if result.allowed
        else _blocked("Wizard mode blocked.", result)
    )


@router.get("/profiles", response_model=ApiResponse)
def profiles(container: ServiceContainerDependency) -> ApiResponse:
    return _ok("Settings profiles.", container.settings_service.list_profiles())


@router.post("/profiles/save-custom", response_model=ApiResponse)
def profile_save(
    request: CustomProfileSaveRequest, container: ServiceContainerDependency
) -> ApiResponse:
    return _ok("Custom profile saved.", container.settings_service.save_custom_profile(request))


@router.post("/profiles/import-preview", response_model=ApiResponse)
def profile_import_preview(
    payload: dict[str, Any], container: ServiceContainerDependency
) -> ApiResponse:
    return _ok("Profile import preview.", container.settings_service.import_preview(payload))


@router.post("/profiles/import-apply", response_model=ApiResponse)
def profile_import_apply(
    request: SettingsImportApplyRequest, container: ServiceContainerDependency
) -> ApiResponse:
    preview = container.settings_service.import_apply(request)
    return (
        _ok("Profile import applied.", preview)
        if preview.valid
        else _blocked("Profile import blocked.", preview)
    )


@router.get("/ui/defaults", response_model=ApiResponse)
def ui_defaults(container: ServiceContainerDependency) -> ApiResponse:
    return _ok("UI settings defaults.", container.settings_service.get_ui_settings())


@router.get("/profiles/{profile_id}", response_model=ApiResponse)
def profile(profile_id: str, container: ServiceContainerDependency) -> ApiResponse:
    found = [
        item for item in container.settings_service.list_profiles() if item.profile_id == profile_id
    ]
    return _ok("Settings profile.", found[0] if found else None)


@router.post("/profiles/{profile_id}/load", response_model=ApiResponse)
def profile_load(
    profile_id: str, request: ProfileLoadRequest, container: ServiceContainerDependency
) -> ApiResponse:
    try:
        results = container.settings_service.load_profile(profile_id, request)
        success = all(result.success for result in results)
        return (
            _ok("Profile loaded.", results)
            if success
            else _blocked("Profile load blocked.", results)
        )
    except ValueError as exc:
        return _blocked(str(exc), {"profile_id": profile_id})


@router.post("/profiles/{profile_id}/export", response_model=ApiResponse)
def profile_export(profile_id: str, container: ServiceContainerDependency) -> ApiResponse:
    found = [
        item for item in container.settings_service.list_profiles() if item.profile_id == profile_id
    ]
    return _ok("Profile export prepared.", found[0] if found else None)


@router.get("/{setting_key}", response_model=ApiResponse)
def get_setting(setting_key: str, container: ServiceContainerDependency) -> ApiResponse:
    entry = container.settings_service.get_setting(setting_key)
    return _ok("Setting metadata.", entry) if entry else _blocked("Unknown setting.", None)


@router.post("/{setting_key}", response_model=ApiResponse)
def update_setting(
    setting_key: str, request: SettingChangeRequest, container: ServiceContainerDependency
) -> ApiResponse:
    result = container.settings_service.update_setting(
        setting_key,
        request.value,
        request.changed_by,
        request.reason,
        request.confirmation,
    )
    return (
        _ok("Setting updated.", result)
        if result.success
        else _blocked("Setting update blocked.", result)
    )
