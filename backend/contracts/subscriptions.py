"""Phase 4 subscription registry contracts."""

from datetime import datetime
from enum import StrEnum

from pydantic import Field, model_validator

from backend.contracts.common import ContractModel
from backend.contracts.market_data import FreshnessStatus, MarketDataSourceMode
from backend.core.time_utils import utc_now


class SubscriptionRole(StrEnum):
    NIFTY_FUTURES_PRIMARY = "NIFTY_FUTURES_PRIMARY"
    NIFTY_SPOT_CONFIRMATION = "NIFTY_SPOT_CONFIRMATION"
    BANKNIFTY_CONFIRMATION = "BANKNIFTY_CONFIRMATION"
    SELECTED_CE = "SELECTED_CE"
    SELECTED_PE = "SELECTED_PE"
    ACTIVE_TRADE_OPTION = "ACTIVE_TRADE_OPTION"
    BREADTH_STOCK = "BREADTH_STOCK"
    OPTION_CHAIN_REFERENCE = "OPTION_CHAIN_REFERENCE"
    OTHER = "OTHER"


class SubscriptionMode(StrEnum):
    LTP = "ltp"
    QUOTE = "quote"
    FULL = "full"


class SubscriptionStatus(StrEnum):
    NOT_CONFIGURED = "NOT_CONFIGURED"
    PENDING = "PENDING"
    SUBSCRIBED = "SUBSCRIBED"
    MODE_SET = "MODE_SET"
    ACTIVE = "ACTIVE"
    STALE = "STALE"
    FAILED = "FAILED"
    UNSUBSCRIBED = "UNSUBSCRIBED"
    BLOCKED = "BLOCKED"


DEFAULT_ROLE_MODES: dict[SubscriptionRole, SubscriptionMode] = {
    SubscriptionRole.SELECTED_CE: SubscriptionMode.FULL,
    SubscriptionRole.SELECTED_PE: SubscriptionMode.FULL,
    SubscriptionRole.ACTIVE_TRADE_OPTION: SubscriptionMode.FULL,
    SubscriptionRole.NIFTY_FUTURES_PRIMARY: SubscriptionMode.QUOTE,
    SubscriptionRole.NIFTY_SPOT_CONFIRMATION: SubscriptionMode.QUOTE,
    SubscriptionRole.BANKNIFTY_CONFIRMATION: SubscriptionMode.QUOTE,
    SubscriptionRole.BREADTH_STOCK: SubscriptionMode.LTP,
    SubscriptionRole.OPTION_CHAIN_REFERENCE: SubscriptionMode.QUOTE,
    SubscriptionRole.OTHER: SubscriptionMode.QUOTE,
}


class SubscriptionRecord(ContractModel):
    instrument_token: int = Field(gt=0)
    tradingsymbol: str = Field(min_length=1, max_length=128)
    exchange: str = Field(min_length=1, max_length=16)
    segment: str | None = None
    instrument_type: str | None = None
    role: SubscriptionRole
    mode: SubscriptionMode
    subscribed: bool = False
    subscription_status: SubscriptionStatus = SubscriptionStatus.PENDING
    reason: str | None = None
    last_tick_time: datetime | None = None
    last_mode_set_time: datetime | None = None
    data_quality_score: float = Field(default=0, ge=0, le=100)
    freshness_status: FreshnessStatus = FreshnessStatus.UNKNOWN
    source_mode: MarketDataSourceMode = MarketDataSourceMode.DISABLED
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)


class RegisterSubscriptionRequest(ContractModel):
    instrument_token: int = Field(gt=0)
    tradingsymbol: str = Field(min_length=1, max_length=128)
    exchange: str = Field(min_length=1, max_length=16)
    segment: str | None = None
    instrument_type: str | None = None
    role: SubscriptionRole
    mode: SubscriptionMode | None = None

    @model_validator(mode="after")
    def set_role_default_mode(self) -> "RegisterSubscriptionRequest":
        if self.mode is None:
            object.__setattr__(self, "mode", DEFAULT_ROLE_MODES[self.role])
        return self


class UnregisterSubscriptionRequest(ContractModel):
    instrument_token: int = Field(gt=0)
