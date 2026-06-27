"""Instrument master lifecycle contracts."""

from datetime import datetime
from enum import StrEnum

from pydantic import Field

from backend.contracts.common import ContractModel


class InstrumentMasterStatusValue(StrEnum):
    NOT_LOADED = "NOT_LOADED"
    LOADING = "LOADING"
    LOADED_FRESH = "LOADED_FRESH"
    LOADED_STALE = "LOADED_STALE"
    FAILED = "FAILED"
    INVALID = "INVALID"


class InstrumentMasterStatus(ContractModel):
    status: InstrumentMasterStatusValue = InstrumentMasterStatusValue.NOT_LOADED
    cache_path: str
    fetched_at: datetime | None = None
    row_count: int = 0
    checksum: str | None = None
    exchanges: list[str] = Field(default_factory=list)
    nfo_available: bool = False
    fresh: bool = False
    message: str = "Instrument master is not loaded."
