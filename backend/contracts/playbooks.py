"""Market Behaviour playbook contracts."""

from enum import StrEnum

from pydantic import Field

from backend.contracts.common import ContractModel
from backend.core.enums import TradeSide


class ActivePlaybook(StrEnum):
    OPENING_MOMENTUM = "OPENING_MOMENTUM"
    OR_BREAKOUT_CONTINUATION = "OR_BREAKOUT_CONTINUATION"
    OR_BREAKDOWN_CONTINUATION = "OR_BREAKDOWN_CONTINUATION"
    GAP_AND_GO_CE = "GAP_AND_GO_CE"
    GAP_AND_GO_PE = "GAP_AND_GO_PE"
    GAP_FADE_CE = "GAP_FADE_CE"
    GAP_FADE_PE = "GAP_FADE_PE"
    VWAP_CONTINUATION_CE = "VWAP_CONTINUATION_CE"
    VWAP_CONTINUATION_PE = "VWAP_CONTINUATION_PE"
    RANGE_EDGE_REVERSAL_CE = "RANGE_EDGE_REVERSAL_CE"
    RANGE_EDGE_REVERSAL_PE = "RANGE_EDGE_REVERSAL_PE"
    TREND_PULLBACK_CE = "TREND_PULLBACK_CE"
    TREND_PULLBACK_PE = "TREND_PULLBACK_PE"
    FAILED_BREAKOUT_PE = "FAILED_BREAKOUT_PE"
    FAILED_BREAKDOWN_CE = "FAILED_BREAKDOWN_CE"
    COMPRESSION_BREAKOUT = "COMPRESSION_BREAKOUT"
    COMPRESSION_BREAKDOWN = "COMPRESSION_BREAKDOWN"
    NO_TRADE_CHOP = "NO_TRADE_CHOP"
    NO_TRADE_TRAP = "NO_TRADE_TRAP"
    NO_TRADE_EVENT = "NO_TRADE_EVENT"
    NO_TRADE_DATA_UNSAFE = "NO_TRADE_DATA_UNSAFE"
    UNKNOWN = "UNKNOWN"


class PlaybookPermission(StrEnum):
    ALLOWED = "ALLOWED"
    WATCH_ONLY = "WATCH_ONLY"
    BLOCKED = "BLOCKED"
    EXPIRED = "EXPIRED"
    DATA_UNSAFE = "DATA_UNSAFE"


class PlaybookContext(ContractModel):
    active_playbook: ActivePlaybook = ActivePlaybook.UNKNOWN
    playbook_family: str = "UNKNOWN"
    side: TradeSide = TradeSide.NONE
    playbook_quality: str = "UNAVAILABLE"
    required_confirmations: list[str] = Field(default_factory=list)
    missing_confirmations: list[str] = Field(default_factory=list)
    invalidation_conditions: list[str] = Field(default_factory=list)
    confidence_base: float = 0
    confidence_cap: float = 100
    playbook_permission: PlaybookPermission = PlaybookPermission.BLOCKED
    reason_summary: list[str] = Field(default_factory=list)
