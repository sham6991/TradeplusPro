"""In-memory settings audit log with secret redaction."""

from __future__ import annotations

from typing import Any

from backend.contracts.settings import REDACTED_MASK, SECRET_KEYS, SettingsAuditEvent
from backend.core.time_utils import utc_now


class SettingsAuditLog:
    def __init__(self) -> None:
        self._events: list[SettingsAuditEvent] = []

    def record(
        self,
        action: str,
        *,
        actor: str,
        success: bool,
        message: str,
        setting_key: str | None = None,
        previous_value: Any = None,
        new_value: Any = None,
        reason: str | None = None,
        dangerous: bool = False,
        metadata: dict[str, Any] | None = None,
    ) -> SettingsAuditEvent:
        event = SettingsAuditEvent(
            audit_log_id=f"SET_AUD_{len(self._events) + 1:06d}",
            timestamp=utc_now(),
            actor=actor,
            action=action,
            setting_key=setting_key,
            success=success,
            previous_value=self._mask(setting_key, previous_value),
            new_value=self._mask(setting_key, new_value),
            reason=reason,
            message=message,
            dangerous=dangerous,
            metadata=self._mask_dict(metadata or {}),
        )
        self._events.append(event)
        return event

    def list_events(self) -> list[SettingsAuditEvent]:
        return list(self._events)

    def _mask(self, key: str | None, value: Any) -> Any:
        if key and key in SECRET_KEYS:
            return REDACTED_MASK
        if isinstance(value, dict):
            return self._mask_dict(value)
        return value

    def _mask_dict(self, payload: dict[str, Any]) -> dict[str, Any]:
        masked: dict[str, Any] = {}
        for key, value in payload.items():
            if key.lower() in SECRET_KEYS or "token" in key.lower() or "secret" in key.lower():
                masked[key] = REDACTED_MASK
            elif isinstance(value, dict):
                masked[key] = self._mask_dict(value)
            else:
                masked[key] = value
        return masked
