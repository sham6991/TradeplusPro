"""Audit contracts that explicitly classify sensitive content."""

from datetime import datetime
from typing import Any

from pydantic import Field

from backend.contracts.common import ContractModel
from backend.core.enums import SafetyLevel
from backend.core.time_utils import utc_now


class AuditEvent(ContractModel):
    event_id: str
    timestamp: datetime = Field(default_factory=utc_now)
    module: str
    event_type: str
    severity: SafetyLevel
    message: str
    details: dict[str, Any] = Field(default_factory=dict)
    user_action: str | None = None
    safe_to_display: bool = True
    contains_sensitive_data: bool = False
