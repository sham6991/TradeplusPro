"""Dangerous setting confirmation and phase-lock guard."""

from __future__ import annotations

from typing import Any

from backend.contracts.settings import (
    DANGEROUS_CONFIRMATION_PHRASE,
    SettingsRegistryEntry,
    SettingsSafetyResult,
)
from backend.core.enums import DangerLevel
from backend.modules.settings.defaults import PHASE_LOCKED_FALSE_KEYS, PHASE_LOCKED_TRUE_KEYS


class SettingsSafetyGuard:
    def evaluate(
        self,
        entry: SettingsRegistryEntry | None,
        value: Any,
        *,
        confirmation: str | None = None,
    ) -> SettingsSafetyResult:
        if entry is None:
            return SettingsSafetyResult(
                allowed=False,
                setting_key="<unknown>",
                danger_level=DangerLevel.CRITICAL,
                blocked=True,
                block_reasons=["Unknown setting."],
            )
        reasons: list[str] = []
        warnings: list[str] = []
        phase_locked = False
        confirmation_required = entry.requires_confirmation or entry.danger_level in {
            DangerLevel.DANGEROUS,
            DangerLevel.CRITICAL,
        }
        if confirmation_required and confirmation != DANGEROUS_CONFIRMATION_PHRASE:
            reasons.append("Dangerous setting requires exact confirmation phrase.")
        if entry.setting_key in PHASE_LOCKED_TRUE_KEYS and value is True:
            phase_locked = True
            reasons.append(f"{entry.setting_key} is phase-locked off in Phase 12.")
        if entry.setting_key in PHASE_LOCKED_FALSE_KEYS and value is False:
            phase_locked = True
            reasons.append(f"{entry.setting_key} is a required safety guard in Phase 12.")
        if entry.setting_key in {"api_secret", "access_token", "request_token"}:
            reasons.append("Secrets cannot be changed through the settings API.")
        if entry.danger_level in {DangerLevel.DANGEROUS, DangerLevel.CRITICAL}:
            warnings.append("Dangerous setting is hidden by default and audit logged.")
        return SettingsSafetyResult(
            allowed=not reasons,
            setting_key=entry.setting_key,
            danger_level=entry.danger_level,
            confirmation_required=confirmation_required,
            confirmation_phrase=DANGEROUS_CONFIRMATION_PHRASE if confirmation_required else None,
            blocked=bool(reasons),
            block_reasons=reasons,
            warnings=warnings,
            phase_locked=phase_locked,
        )
