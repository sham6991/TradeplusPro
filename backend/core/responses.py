"""Central API response envelope."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from backend.core.time_utils import utc_now


class ApiResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    success: bool
    message: str
    data: Any | None = None
    error_code: str | None = None
    warnings: list[str] = Field(default_factory=list)
    request_id: str | None = None
    timestamp: datetime = Field(default_factory=utc_now)
