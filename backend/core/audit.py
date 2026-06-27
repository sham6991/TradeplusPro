"""In-memory Phase 2 audit service with secret-field rejection."""

from collections import deque
from uuid import uuid4

from backend.contracts.audit import AuditEvent
from backend.contracts.common import ModuleStatusSnapshot
from backend.core.enums import ModuleStatus, SafetyLevel

_SENSITIVE_KEYS = {"api_secret", "access_token", "request_token", "password", "enctoken"}


class AuditService:
    def __init__(self, max_events: int = 100) -> None:
        self._events: deque[AuditEvent] = deque(maxlen=max_events)

    def get_status(self) -> ModuleStatusSnapshot:
        return ModuleStatusSnapshot(
            module="audit",
            status=ModuleStatus.READY,
            message="In-memory non-sensitive audit events are available.",
        )

    def record_event(
        self,
        *,
        module: str,
        event_type: str,
        message: str,
        severity: SafetyLevel = SafetyLevel.INFO,
        details: dict[str, object] | None = None,
        user_action: str | None = None,
    ) -> AuditEvent:
        safe_details = details or {}
        unsafe_keys = [
            key
            for key, value in safe_details.items()
            if key.lower() in _SENSITIVE_KEYS and value != "[REDACTED]"
        ]
        if unsafe_keys:
            raise ValueError("Sensitive values are not accepted by AuditService")
        event = AuditEvent(
            event_id=str(uuid4()),
            module=module,
            event_type=event_type,
            severity=severity,
            message=message,
            details=safe_details,
            user_action=user_action,
        )
        self._events.append(event)
        return event

    def list_recent_events(self, limit: int = 20) -> list[AuditEvent]:
        return list(self._events)[-limit:]
