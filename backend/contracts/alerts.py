"""UI alert contracts for the Phase 12 Control Room."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import Field, model_validator

from backend.contracts.common import ContractModel
from backend.core.time_utils import utc_now


class UiAlert(ContractModel):
    alert_id: str
    severity: str
    title: str
    message: str
    source: str
    module: str = ""
    age_label: str = "now"
    action_label: str | None = None
    route: str | None = None
    blocked: bool = False
    timestamp: datetime = Field(default_factory=utc_now)
    metadata: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="before")
    @classmethod
    def _derive_display_fields(cls, values: Any) -> Any:
        if isinstance(values, dict):
            values = dict(values)
            values.setdefault("module", values.get("source", "system"))
            values.setdefault("age_label", "now")
        return values


class UiAlertCenter(ContractModel):
    alerts: list[UiAlert] = Field(default_factory=list)
    critical_count: int = 0
    warning_count: int = 0
    generated_at: datetime = Field(default_factory=utc_now)
