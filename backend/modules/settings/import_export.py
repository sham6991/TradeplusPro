"""Settings import/export service."""

from __future__ import annotations

from typing import Any

from backend.contracts.settings import (
    SettingsExportOptions,
    SettingsExportPayload,
    SettingsImportPreview,
    SettingsProfile,
)
from backend.core.time_utils import utc_now


class SettingsImportExportService:
    def export(
        self,
        values: dict[str, Any],
        excluded: list[str],
        profiles: list[SettingsProfile],
        options: SettingsExportOptions,
    ) -> SettingsExportPayload:
        return SettingsExportPayload(
            exported_at=utc_now(),
            settings=values,
            profiles=profiles if options.include_profiles else [],
            excluded_secret_keys=excluded,
            warnings=["Secrets are excluded by default."],
        )

    def preview(
        self,
        payload: dict[str, Any],
        current_values: dict[str, Any],
        secret_keys: set[str],
        blocked: dict[str, list[str]],
    ) -> SettingsImportPreview:
        settings = payload.get("settings", payload)
        changed: dict[str, dict[str, Any]] = {}
        preserved: list[str] = []
        for key, value in settings.items():
            if key in secret_keys:
                preserved.append(key)
                continue
            if key in current_values and current_values[key] != value:
                changed[key] = {"from": current_values[key], "to": value}
        return SettingsImportPreview(
            valid=not blocked,
            changed_settings=changed,
            blocked_settings=blocked,
            secret_keys_preserved=sorted(preserved),
            warnings=["Import must be explicitly applied after preview."],
        )
