"""Explainability contract for every market permission."""

from datetime import datetime

from pydantic import Field

from backend.contracts.common import ContractModel
from backend.core.enums import TradePermission, TradeSide
from backend.core.time_utils import utc_now


class MarketReasoningSnapshot(ContractModel):
    decision_id: str
    generated_at: datetime = Field(default_factory=utc_now)
    headline: str
    permission: TradePermission
    preferred_side: TradeSide
    confidence: float
    active_playbook: str | None = None
    top_positive_factors: list[str] = Field(default_factory=list)
    top_negative_factors: list[str] = Field(default_factory=list)
    missing_confirmations: list[str] = Field(default_factory=list)
    block_reasons: list[str] = Field(default_factory=list)
    cap_reasons: list[str] = Field(default_factory=list)
    what_to_wait_for: list[str] = Field(default_factory=list)
    invalidation_conditions: list[str] = Field(default_factory=list)
    plain_english_summary: str
    module_trace: list[str] = Field(default_factory=list)
