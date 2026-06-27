"""Settings validation engine."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from backend.contracts.settings import SettingsRegistryEntry, SettingsValidationResult
from backend.core.enums import SettingValueType
from backend.modules.settings.defaults import PHASE_LOCKED_FALSE_KEYS, PHASE_LOCKED_TRUE_KEYS


class SettingsValidationEngine:
    def validate(self, entry: SettingsRegistryEntry | None, value: Any) -> SettingsValidationResult:
        if entry is None:
            return SettingsValidationResult(
                valid=False,
                setting_key="<unknown>",
                requested_value=value,
                errors=["Unknown setting."],
            )
        errors: list[str] = []
        warnings: list[str] = []
        normalized = value
        if entry.secret:
            errors.append("Secret settings are write-only through the credential workflow.")
        normalized = self._normalize(entry, value, errors)
        if entry.allowed_values and normalized not in entry.allowed_values:
            errors.append(
                f"Value must be one of: {', '.join(str(item) for item in entry.allowed_values)}."
            )
        if isinstance(normalized, (int, float)) and not isinstance(normalized, bool):
            if entry.min_value is not None and float(normalized) < entry.min_value:
                errors.append(f"Value must be >= {entry.min_value:g}.")
            if entry.max_value is not None and float(normalized) > entry.max_value:
                errors.append(f"Value must be <= {entry.max_value:g}.")
        if entry.setting_key == "selected_lots" and int(normalized) < 1:
            errors.append("selected_lots must be >= 1.")
        if (
            entry.setting_key in {"paper_initial_balance", "backtest_initial_balance"}
            and float(normalized) <= 0
        ):
            errors.append("Balance must be greater than zero.")
        if entry.setting_key == "local_server_port" and not 1024 <= int(normalized) <= 65535:
            errors.append("local_server_port must be between 1024 and 65535.")
        if entry.setting_key == "broker_execution_mode" and normalized not in {
            "DISABLED",
            "DRY_RUN",
            "FAKE_BROKER",
        }:
            errors.append("Real broker execution mode is phase-locked in Phase 12.")
        if entry.value_type is SettingValueType.PATH and isinstance(normalized, str):
            try:
                Path(normalized)
            except Exception:
                errors.append("Path value is not valid on this system.")
        if entry.setting_key in PHASE_LOCKED_TRUE_KEYS and normalized is True:
            errors.append(f"{entry.setting_key} cannot be enabled in Phase 12.")
        if entry.setting_key in PHASE_LOCKED_FALSE_KEYS and normalized is False:
            errors.append(f"{entry.setting_key} cannot be disabled in Phase 12.")
        return SettingsValidationResult(
            valid=not errors,
            setting_key=entry.setting_key,
            requested_value=value,
            normalized_value=normalized,
            errors=errors,
            warnings=warnings,
            requires_confirmation=entry.requires_confirmation,
            requires_restart=entry.requires_restart,
            requires_reconnect=entry.requires_reconnect,
            requires_no_active_trade=entry.requires_no_active_trade,
            requires_no_pending_order=entry.requires_no_pending_order,
            requires_no_running_backtest=entry.requires_no_running_backtest,
            requires_no_active_paper_trade=entry.requires_no_active_paper_trade,
            requires_broker_reconciliation_clear=entry.requires_broker_reconciliation_clear,
            requires_kill_switch_clear=entry.requires_kill_switch_clear,
            phase_locked=bool(
                (entry.setting_key in PHASE_LOCKED_TRUE_KEYS and normalized is True)
                or (entry.setting_key in PHASE_LOCKED_FALSE_KEYS and normalized is False)
            ),
        )

    @staticmethod
    def _normalize(entry: SettingsRegistryEntry, value: Any, errors: list[str]) -> Any:
        try:
            if entry.value_type is SettingValueType.BOOLEAN:
                if isinstance(value, bool):
                    return value
                if isinstance(value, str) and value.lower() in {"true", "false"}:
                    return value.lower() == "true"
                errors.append("Value must be a boolean.")
                return value
            if entry.value_type is SettingValueType.INTEGER:
                if isinstance(value, bool):
                    errors.append("Value must be an integer, not a boolean.")
                    return value
                return int(value)
            if entry.value_type is SettingValueType.FLOAT:
                if isinstance(value, bool):
                    errors.append("Value must be a number, not a boolean.")
                    return value
                return float(value)
            if entry.value_type in {
                SettingValueType.STRING,
                SettingValueType.ENUM,
                SettingValueType.PATH,
            }:
                if not isinstance(value, str):
                    errors.append("Value must be a string.")
                    return value
                return value
        except (TypeError, ValueError):
            errors.append(f"Value cannot be converted to {entry.value_type.value.lower()}.")
        return value
