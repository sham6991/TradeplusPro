"""Module 9 settings, configuration, and user-input governance service."""

from __future__ import annotations

from typing import Any

from app.settings import Settings
from backend.contracts.common import ModuleStatusSnapshot
from backend.contracts.settings import (
    DANGEROUS_CONFIRMATION_PHRASE,
    SECRET_KEYS,
    BulkSettingChangeRequest,
    CustomProfileSaveRequest,
    ModeReview,
    ModeSettingsView,
    ModeSwitchResult,
    ProfileLoadRequest,
    SettingChangeResult,
    SettingsAuditEvent,
    SettingsExportOptions,
    SettingsExportPayload,
    SettingsImportApplyRequest,
    SettingsImportPreview,
    SettingsProfile,
    SettingsRegistryEntry,
    SettingsRegistrySnapshot,
    SettingsResetRequest,
    SettingsResetResult,
    SettingsSearchResult,
    UiSettingModel,
    WizardStatus,
)
from backend.core.enums import AppMode, DangerLevel, ModuleStatus
from backend.modules.settings.audit import SettingsAuditLog
from backend.modules.settings.dependency import SettingsDependencyEngine
from backend.modules.settings.duplicate_detector import DuplicateSettingsDetector
from backend.modules.settings.explanations import SettingsExplanationsRegistry
from backend.modules.settings.import_export import SettingsImportExportService
from backend.modules.settings.mode_filter import ModeAwareSettingsFilter, ModeSwitchGuard
from backend.modules.settings.profiles import SettingsProfileManager
from backend.modules.settings.registry import SettingsRegistry
from backend.modules.settings.reset import SettingsResetService
from backend.modules.settings.review import ModeReadinessReviewEngine
from backend.modules.settings.safety_guard import SettingsSafetyGuard
from backend.modules.settings.search import SettingsSearchService
from backend.modules.settings.ui_adapter import SettingsUiAdapter
from backend.modules.settings.validator import SettingsValidationEngine
from backend.modules.settings.wizard import SetupWizardEngine


class SettingsService:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._registry = SettingsRegistry(settings)
        self._validator = SettingsValidationEngine()
        self._dependencies = SettingsDependencyEngine()
        self._safety = SettingsSafetyGuard()
        self._mode_filter = ModeAwareSettingsFilter()
        self._mode_switch = ModeSwitchGuard()
        self._wizard = SetupWizardEngine()
        self._profiles = SettingsProfileManager()
        self._search = SettingsSearchService()
        self._review = ModeReadinessReviewEngine()
        self._import_export = SettingsImportExportService()
        self._reset = SettingsResetService()
        self._audit = SettingsAuditLog()
        self._explanations = SettingsExplanationsRegistry()
        self._ui = SettingsUiAdapter()
        self._duplicate_detector = DuplicateSettingsDetector()
        self.current_mode = AppMode.DRY_RUN
        self.runtime_state: dict[str, bool] = {
            "active_trade_exists": False,
            "pending_order_exists": False,
            "active_real_trade_exists": False,
            "pending_real_order_exists": False,
            "broker_state_unknown": False,
            "reconciliation_required": False,
            "manual_intervention_detected": False,
            "kill_switch_locked": False,
            "active_paper_trade_exists": False,
            "pending_paper_order_exists": False,
            "backtest_running": False,
            "settings_import_pending": False,
            "profile_load_pending": False,
            "data_replay_running": False,
        }

    def get_status(self) -> ModuleStatusSnapshot:
        return ModuleStatusSnapshot(
            module="settings",
            status=ModuleStatus.READY,
            message=(
                "Phase 12 settings governance is active; dangerous settings are protected "
                "and broad real execution remains locked."
            ),
        )

    def set_runtime_state(self, **flags: bool) -> dict[str, bool]:
        self.runtime_state.update(flags)
        return dict(self.runtime_state)

    def get_registry(self) -> SettingsRegistrySnapshot:
        return self._registry.snapshot()

    def get_setting(self, setting_key: str) -> SettingsRegistryEntry | None:
        return self._registry.get_entry(setting_key)

    def list_settings(
        self,
        view: str | None = None,
        mode: AppMode | str | None = None,
        include_advanced: bool = False,
        include_dangerous: bool = False,
    ) -> list[SettingsRegistryEntry]:
        selected_mode = self._coerce_mode(mode) if mode is not None else None
        if (
            view is None
            and selected_mode is None
            and not include_advanced
            and not include_dangerous
        ):
            return self._registry.list_entries()
        return self._mode_filter.filter(
            self._registry.list_entries(),
            mode=selected_mode,
            view=view,
            include_advanced=include_advanced,
            include_dangerous=include_dangerous,
        )

    def validate_setting_change(self, setting_key: str, value: Any) -> Any:
        return self._validator.validate(self.get_setting(setting_key), value)

    def update_setting(
        self,
        setting_key: str,
        value: Any,
        changed_by: str = "local_user",
        reason: str | None = None,
        confirmation: str | None = None,
    ) -> SettingChangeResult:
        entry = self.get_setting(setting_key)
        previous = entry.current_value if entry else None
        validation = self._validator.validate(entry, value)
        normalized = validation.normalized_value
        dependencies = self._dependencies.check(entry, self.runtime_state)
        safety = self._safety.evaluate(entry, normalized, confirmation=confirmation)
        dangerous = bool(
            entry and entry.danger_level in {DangerLevel.DANGEROUS, DangerLevel.CRITICAL}
        )
        if entry and previous == self._registry.mask_value(setting_key, normalized):
            audit = self._audit.record(
                "setting_noop",
                actor=changed_by,
                success=True,
                setting_key=setting_key,
                previous_value=previous,
                new_value=normalized,
                reason=reason,
                dangerous=dangerous,
                message="Setting already had requested value.",
            )
            return SettingChangeResult(
                success=True,
                setting_key=setting_key,
                previous_value=previous,
                current_value=previous,
                validation=validation,
                dependencies=dependencies,
                safety=safety.model_copy(
                    update={"allowed": True, "blocked": False, "block_reasons": []}
                ),
                audit_log_id=audit.audit_log_id,
                message="No change required.",
            )
        success = validation.valid and dependencies.allowed and safety.allowed
        if success and entry:
            updated = self._registry.set_value(setting_key, normalized)
            audit = self._audit.record(
                "setting_change",
                actor=changed_by,
                success=True,
                setting_key=setting_key,
                previous_value=previous,
                new_value=normalized,
                reason=reason,
                dangerous=dangerous,
                message="Setting updated after validation.",
            )
            updated = updated.model_copy(
                update={
                    "last_changed_at": audit.timestamp,
                    "changed_by": changed_by,
                    "change_reason": reason,
                    "audit_log_id": audit.audit_log_id,
                }
            )
            return SettingChangeResult(
                success=True,
                setting_key=setting_key,
                previous_value=previous,
                current_value=updated.current_value,
                validation=validation,
                dependencies=dependencies,
                safety=safety,
                audit_log_id=audit.audit_log_id,
                message="Setting updated.",
            )
        reasons = validation.errors + dependencies.block_reasons + safety.block_reasons
        audit = self._audit.record(
            "setting_change_blocked",
            actor=changed_by,
            success=False,
            setting_key=setting_key,
            previous_value=previous,
            new_value=value,
            reason=reason,
            dangerous=dangerous,
            message="; ".join(reasons) or "Setting change blocked.",
        )
        return SettingChangeResult(
            success=False,
            setting_key=setting_key,
            previous_value=previous,
            current_value=previous,
            validation=validation,
            dependencies=dependencies,
            safety=safety,
            audit_log_id=audit.audit_log_id,
            message="; ".join(reasons) or "Setting change blocked.",
        )

    def bulk_update(
        self, changes: BulkSettingChangeRequest | dict[str, Any]
    ) -> list[SettingChangeResult]:
        if isinstance(changes, BulkSettingChangeRequest):
            payload = changes.changes
            actor = changes.changed_by
            reason = changes.reason
            confirmation = changes.confirmation
        else:
            payload = changes
            actor = "local_user"
            reason = None
            confirmation = None
        return [
            self.update_setting(key, value, actor, reason, confirmation)
            for key, value in payload.items()
        ]

    def filter_by_mode(
        self, mode: AppMode | str, *, view: str | None = "basic", include_dangerous: bool = False
    ) -> ModeSettingsView:
        return self._mode_filter.view(
            self._registry.list_entries(),
            mode=self._coerce_mode(mode),
            view=view,
            include_dangerous=include_dangerous,
        )

    def request_mode_switch(self, mode: AppMode | str) -> ModeSwitchResult:
        requested = self._coerce_mode(mode)
        result = self._mode_switch.evaluate(self.current_mode, requested, self.runtime_state)
        if result.allowed:
            self.current_mode = requested
            self._audit.record(
                "mode_switch",
                actor="local_user",
                success=True,
                message=f"Mode switched to {requested.value}.",
                metadata={"requested_mode": requested.value},
            )
        else:
            self._audit.record(
                "mode_switch_blocked",
                actor="local_user",
                success=False,
                message="; ".join(result.block_reasons),
                metadata={"requested_mode": requested.value},
            )
        return result

    def get_mode_review(self, mode: AppMode | str) -> ModeReview:
        return self._review.review(self._coerce_mode(mode), self.runtime_state)

    def search_settings(self, query: str, include_dangerous: bool = False) -> SettingsSearchResult:
        return self._search.search(
            self._registry.list_entries(), query, include_dangerous=include_dangerous
        )

    def get_audit_log(self, filters: dict[str, Any] | None = None) -> list[SettingsAuditEvent]:
        events = self._audit.list_events()
        if not filters:
            return events
        setting_key = filters.get("setting_key")
        if setting_key:
            events = [event for event in events if event.setting_key == setting_key]
        return events

    def reset_settings(
        self, request: SettingsResetRequest | str = "all_non_sensitive"
    ) -> SettingsResetResult:
        if isinstance(request, SettingsResetRequest):
            scope = request.scope
            actor = request.changed_by
            reason = request.reason
            include_credentials = request.include_credentials
        else:
            scope = request
            actor = "local_user"
            reason = None
            include_credentials = False
        active = self.runtime_state.get("active_trade_exists", False) or self.runtime_state.get(
            "pending_order_exists", False
        )
        plan = self._reset.plan(
            scope=scope,
            keys=[entry.setting_key for entry in self._registry.list_entries()],
            secret_keys=SECRET_KEYS,
            active_trade=active,
            include_credentials=include_credentials,
        )
        if plan.success:
            for key in plan.reset_keys:
                if key not in SECRET_KEYS:
                    self._registry.reset_value(key)
        audit = self._audit.record(
            "settings_reset",
            actor=actor,
            success=plan.success,
            reason=reason,
            message="Settings reset applied." if plan.success else "; ".join(plan.blocked_reasons),
            metadata={"scope": scope, "reset_keys": plan.reset_keys},
        )
        return plan.model_copy(update={"audit_log_id": audit.audit_log_id})

    def export_settings(
        self, options: SettingsExportOptions | None = None
    ) -> SettingsExportPayload:
        selected_options = options or SettingsExportOptions()
        values, excluded = self._registry.exportable_values(
            include_secrets=selected_options.include_secrets
        )
        payload = self._import_export.export(
            values, excluded, self.list_profiles(), selected_options
        )
        self._audit.record(
            "settings_export",
            actor="local_user",
            success=True,
            message="Settings export prepared without secrets.",
            metadata={"excluded_secret_keys": excluded},
        )
        return payload

    def import_preview(self, payload: dict[str, Any]) -> SettingsImportPreview:
        settings_payload = payload.get("settings", payload)
        blocked: dict[str, list[str]] = {}
        for key, value in settings_payload.items():
            if key in SECRET_KEYS:
                continue
            entry = self.get_setting(key)
            validation = self._validator.validate(entry, value)
            safety = self._safety.evaluate(entry, validation.normalized_value)
            reasons = validation.errors + safety.block_reasons
            if reasons:
                blocked[key] = reasons
        current = {
            entry.setting_key: self._registry.get_value(entry.setting_key)
            for entry in self._registry.list_entries()
        }
        return self._import_export.preview(payload, current, SECRET_KEYS, blocked)

    def import_apply(self, request: SettingsImportApplyRequest) -> SettingsImportPreview:
        preview = self.import_preview(request.payload)
        if not preview.valid:
            self._audit.record(
                "settings_import_blocked",
                actor=request.changed_by,
                success=False,
                reason=request.reason,
                message="Import blocked by validation.",
                metadata={"blocked_settings": preview.blocked_settings},
            )
            return preview
        for key, diff in preview.changed_settings.items():
            self.update_setting(
                key,
                diff["to"],
                request.changed_by,
                request.reason,
                request.confirmation,
            )
        self._audit.record(
            "settings_import_apply",
            actor=request.changed_by,
            success=True,
            reason=request.reason,
            message="Settings import applied.",
            metadata={"changed": list(preview.changed_settings)},
        )
        return preview

    def list_profiles(self) -> list[SettingsProfile]:
        return self._profiles.list_profiles()

    def load_profile(
        self, profile_id: str, request: ProfileLoadRequest | None = None
    ) -> list[SettingChangeResult]:
        profile = self._profiles.get(profile_id)
        if profile is None:
            raise ValueError("Unknown profile.")
        req = request or ProfileLoadRequest()
        results: list[SettingChangeResult] = []
        for key, value in profile.settings.items():
            entry = self.get_setting(key)
            if entry and entry.current_value == value:
                continue
            results.append(
                self.update_setting(key, value, req.changed_by, req.reason, req.confirmation)
            )
        self._audit.record(
            "profile_load",
            actor=req.changed_by,
            success=all(result.success for result in results),
            reason=req.reason,
            message=f"Profile {profile_id} load attempted.",
            metadata={"profile_id": profile_id},
        )
        return results

    def save_custom_profile(
        self, profile: CustomProfileSaveRequest | SettingsProfile
    ) -> SettingsProfile:
        if isinstance(profile, CustomProfileSaveRequest):
            created = SettingsProfile(
                profile_id=profile.profile_id,
                display_name=profile.display_name,
                description=profile.description,
                mode=profile.mode,
                settings=profile.settings,
                built_in=False,
            )
        else:
            created = profile
        saved = self._profiles.save_custom(created)
        self._audit.record(
            "profile_save",
            actor="local_user",
            success=True,
            message=f"Custom profile {saved.profile_id} saved.",
            metadata={"profile_id": saved.profile_id},
        )
        return saved

    def get_wizard_status(self, mode: AppMode | str | None = None) -> WizardStatus:
        return self._wizard.status(
            self._coerce_mode(mode) if mode else self.current_mode, self.runtime_state
        )

    def get_wizard_steps(self, mode: AppMode | str | None = None) -> list[Any]:
        return self._wizard.steps(
            self._coerce_mode(mode) if mode else self.current_mode, self.runtime_state
        )

    def complete_wizard_step(
        self, step_id: str, inputs: dict[str, Any] | None = None, mode: AppMode | str | None = None
    ) -> WizardStatus:
        for key, value in (inputs or {}).items():
            self.update_setting(key, value, "local_user", f"wizard:{step_id}")
        status = self._wizard.complete_step(
            step_id, self._coerce_mode(mode) if mode else self.current_mode, self.runtime_state
        )
        self._audit.record(
            "wizard_step_complete",
            actor="local_user",
            success=True,
            message=f"Wizard step {step_id} completed.",
            metadata={"step_id": step_id},
        )
        return status

    def get_dangerous_settings(self, expert_mode: bool = False) -> list[SettingsRegistryEntry]:
        if not expert_mode:
            return []
        return [
            entry
            for entry in self._registry.list_entries()
            if entry.danger_level in {DangerLevel.DANGEROUS, DangerLevel.CRITICAL}
        ]

    def attempt_dangerous_change(
        self,
        setting_key: str,
        value: Any,
        confirmation: str | None,
        reason: str | None = None,
    ) -> SettingChangeResult:
        return self.update_setting(setting_key, value, "local_user", reason, confirmation)

    def get_tooltip(self, setting_key: str) -> str:
        entry = self.get_setting(setting_key)
        return entry.tooltip if entry else self._explanations.get(setting_key)

    def get_ui_settings(self) -> UiSettingModel:
        return self._ui.get_defaults()

    def duplicate_report(self) -> list[Any]:
        return self._duplicate_detector.detect(self._registry.list_entries())

    def get_safe_defaults(self) -> dict[str, Any]:
        return {entry.setting_key: entry.default_value for entry in self._registry.list_entries()}

    @staticmethod
    def _coerce_mode(mode: AppMode | str | None) -> AppMode:
        if mode is None:
            return AppMode.DRY_RUN
        if isinstance(mode, AppMode):
            return mode
        return AppMode(mode.upper())


def confirmation_phrase() -> str:
    return DANGEROUS_CONFIRMATION_PHRASE
