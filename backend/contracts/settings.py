"""Institutional settings governance contracts for Phase 10."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import Field

from backend.contracts.common import ContractModel
from backend.core.enums import (
    AppMode,
    DangerLevel,
    ModuleOwner,
    SettingCategory,
    SettingLevel,
    SettingValueType,
)

SECRET_MASK = "[MANAGED_BY_CREDENTIAL_VAULT]"  # nosec
REDACTED_MASK = "[REDACTED]"
DANGEROUS_CONFIRMATION_PHRASE = "CONFIRM_DANGEROUS_SETTING"
SECRET_KEYS = {
    "api_key",
    "api_secret",
    "access_token",
    "request_token",
    "enctoken",
    "public_token",
    "checksum",
}


class SettingsRegistryEntry(ContractModel):
    setting_key: str
    display_name: str
    module_owner: ModuleOwner | str = ModuleOwner.MODULE_9_SETTINGS
    category: SettingCategory | str
    subcategory: str = "General"
    description: str
    tooltip: str = "Governed setting."
    default_value: Any
    current_value: Any
    value_type: SettingValueType = SettingValueType.STRING
    allowed_values: list[Any] = Field(default_factory=list)
    min_value: float | None = None
    max_value: float | None = None
    unit: str | None = None
    required_for_modes: list[AppMode] = Field(default_factory=list)
    optional_for_modes: list[AppMode] = Field(default_factory=list)
    visible_in_basic_view: bool = True
    visible_in_advanced_view: bool = True
    visible_in_expert_view: bool = True
    danger_level: DangerLevel = DangerLevel.LOW
    setting_level: SettingLevel = SettingLevel.IMPORTANT
    requires_confirmation: bool = False
    requires_restart: bool = False
    requires_reconnect: bool = False
    requires_no_active_trade: bool = False
    requires_no_pending_order: bool = False
    requires_no_running_backtest: bool = False
    requires_no_active_paper_trade: bool = False
    requires_broker_reconciliation_clear: bool = False
    requires_kill_switch_clear: bool = False
    validation_rule: str | None = None
    dependency_rule: str | None = None
    affects_modules: list[ModuleOwner | str] = Field(default_factory=list)
    affected_capabilities: list[str] = Field(default_factory=list)
    safe_default_reason: str = "Safe default retained by settings governance."
    last_changed_at: datetime | None = None
    changed_by: str | None = None
    change_reason: str | None = None
    audit_log_id: str | None = None
    sensitive: bool = False
    secret: bool = False
    exportable: bool = True
    importable: bool = True
    introduced_in_phase: int = 10
    deprecated: bool = False
    replacement_setting_key: str | None = None


class DuplicateSettingsReport(ContractModel):
    duplicate_group_id: str
    canonical_key: str
    duplicate_keys: list[str]
    modules_affected: list[ModuleOwner | str] = Field(default_factory=list)
    severity: DangerLevel = DangerLevel.MEDIUM
    recommended_action: str
    auto_migration_available: bool = False


class SettingsValidationResult(ContractModel):
    valid: bool
    setting_key: str
    requested_value: Any = None
    normalized_value: Any = None
    errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    requires_confirmation: bool = False
    requires_restart: bool = False
    requires_reconnect: bool = False
    requires_no_active_trade: bool = False
    requires_no_pending_order: bool = False
    requires_no_running_backtest: bool = False
    requires_no_active_paper_trade: bool = False
    requires_broker_reconciliation_clear: bool = False
    requires_kill_switch_clear: bool = False
    phase_locked: bool = False


class SettingsDependencyResult(ContractModel):
    allowed: bool
    setting_key: str
    blocked: bool = False
    block_reasons: list[str] = Field(default_factory=list)
    required_actions: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class SettingsSafetyResult(ContractModel):
    allowed: bool
    setting_key: str
    danger_level: DangerLevel
    confirmation_required: bool = False
    confirmation_phrase: str | None = None
    blocked: bool = False
    block_reasons: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    phase_locked: bool = False


class SettingChangeRequest(ContractModel):
    value: Any
    changed_by: str = "local_user"
    reason: str | None = None
    confirmation: str | None = None


class BulkSettingChangeRequest(ContractModel):
    changes: dict[str, Any]
    changed_by: str = "local_user"
    reason: str | None = None
    confirmation: str | None = None


class SettingChangeResult(ContractModel):
    success: bool
    setting_key: str
    previous_value: Any = None
    current_value: Any = None
    validation: SettingsValidationResult
    dependencies: SettingsDependencyResult
    safety: SettingsSafetyResult
    audit_log_id: str | None = None
    message: str


class ModeSwitchRequest(ContractModel):
    mode: AppMode
    changed_by: str = "local_user"
    reason: str | None = None


class ModeSwitchResult(ContractModel):
    allowed: bool
    current_mode: AppMode
    requested_mode: AppMode
    blocked: bool = False
    block_reasons: list[str] = Field(default_factory=list)
    required_actions: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    real_order_execution_allowed: bool = False


class ModeSettingsView(ContractModel):
    mode: AppMode
    settings: list[SettingsRegistryEntry]
    hidden_count: int = 0
    dangerous_hidden_count: int = 0
    real_order_execution_allowed: bool = False


class ModeReviewItem(ContractModel):
    item_id: str
    label: str
    status: str
    required: bool = True
    blocked: bool = False
    message: str


class ModeReview(ContractModel):
    mode: AppMode
    ready: bool
    real_order_execution_allowed: bool = False
    items: list[ModeReviewItem] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    blocked_reasons: list[str] = Field(default_factory=list)


class WizardStep(ContractModel):
    step_id: str
    mode: AppMode
    title: str
    description: str
    setting_keys: list[str] = Field(default_factory=list)
    complete: bool = False
    blocked: bool = False
    block_reasons: list[str] = Field(default_factory=list)


class WizardStatus(ContractModel):
    mode: AppMode
    complete: bool
    completed_steps: int
    total_steps: int
    steps: list[WizardStep] = Field(default_factory=list)


class WizardStepCompleteRequest(ContractModel):
    inputs: dict[str, Any] = Field(default_factory=dict)
    changed_by: str = "local_user"
    confirmation: str | None = None


class SettingsProfile(ContractModel):
    profile_id: str
    display_name: str
    description: str
    mode: AppMode
    settings: dict[str, Any] = Field(default_factory=dict)
    dangerous: bool = False
    real_ready: bool = False
    built_in: bool = True
    warnings: list[str] = Field(default_factory=list)


class ProfileLoadRequest(ContractModel):
    changed_by: str = "local_user"
    reason: str | None = None
    confirmation: str | None = None
    overwrite_secrets: bool = False


class CustomProfileSaveRequest(ContractModel):
    profile_id: str
    display_name: str
    description: str = ""
    mode: AppMode = AppMode.DRY_RUN
    settings: dict[str, Any] = Field(default_factory=dict)


class SettingsSearchResult(ContractModel):
    query: str
    results: list[SettingsRegistryEntry]
    total: int
    dangerous_hidden_count: int = 0


class SettingsAuditEvent(ContractModel):
    audit_log_id: str
    timestamp: datetime
    actor: str
    action: str
    setting_key: str | None = None
    success: bool
    previous_value: Any = None
    new_value: Any = None
    reason: str | None = None
    message: str
    dangerous: bool = False
    metadata: dict[str, Any] = Field(default_factory=dict)


class SettingsExportOptions(ContractModel):
    include_profiles: bool = True
    include_audit: bool = False
    include_secrets: bool = False
    scope: str = "all"


class SettingsExportPayload(ContractModel):
    exported_at: datetime
    phase: int = 10
    settings: dict[str, Any]
    profiles: list[SettingsProfile] = Field(default_factory=list)
    excluded_secret_keys: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class SettingsImportPreview(ContractModel):
    valid: bool
    changed_settings: dict[str, dict[str, Any]] = Field(default_factory=dict)
    blocked_settings: dict[str, list[str]] = Field(default_factory=dict)
    secret_keys_preserved: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class SettingsImportApplyRequest(ContractModel):
    payload: dict[str, Any]
    changed_by: str = "local_user"
    reason: str | None = None
    confirmation: str | None = None
    overwrite_secrets: bool = False


class SettingsResetRequest(ContractModel):
    scope: str = "all_non_sensitive"
    changed_by: str = "local_user"
    reason: str | None = None
    confirmation: str | None = None
    include_credentials: bool = False


class SettingsResetResult(ContractModel):
    success: bool
    reset_keys: list[str] = Field(default_factory=list)
    skipped_keys: list[str] = Field(default_factory=list)
    blocked_reasons: list[str] = Field(default_factory=list)
    audit_log_id: str | None = None


class UiSettingModel(ContractModel):
    theme: str = "dark"
    compact_mode: bool = False
    default_landing_page: str = "settings"
    show_dangerous_settings: bool = False


class SettingsRegistrySnapshot(ContractModel):
    total_settings: int
    duplicates: list[DuplicateSettingsReport] = Field(default_factory=list)
    exact_duplicate_count: int = 0
    semantic_duplicate_count: int = 0
    dangerous_count: int = 0
    secret_count: int = 0
    entries: list[SettingsRegistryEntry]
