"""Paper order, fill, and trade state contracts."""

from datetime import datetime
from enum import StrEnum

from pydantic import Field, model_validator

from backend.contracts.common import ContractModel
from backend.contracts.market_data import CanonicalTick
from backend.core.time_utils import utc_now


class PaperFillModel(StrEnum):
    CONSERVATIVE = "CONSERVATIVE"
    REALISTIC = "REALISTIC"
    OPTIMISTIC = "OPTIMISTIC"


class FillSource(StrEnum):
    DEPTH = "DEPTH"
    LTP_FALLBACK = "LTP_FALLBACK"
    NONE = "NONE"


class RealFillConfidence(StrEnum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    UNLIKELY = "UNLIKELY"


class PaperOrderRole(StrEnum):
    ENTRY = "ENTRY"
    PROTECTIVE_SL = "PROTECTIVE_SL"
    TARGET_EXIT = "TARGET_EXIT"
    STRATEGY_EXIT = "STRATEGY_EXIT"
    EMERGENCY_EXIT = "EMERGENCY_EXIT"
    SQUARE_OFF_EXIT = "SQUARE_OFF_EXIT"


class TransactionType(StrEnum):
    BUY = "BUY"
    SELL = "SELL"


class PaperOrderType(StrEnum):
    LIMIT = "LIMIT"
    SL = "SL"


class PaperOrderStatus(StrEnum):
    PAPER_ORDER_REQUESTED = "PAPER_ORDER_REQUESTED"
    PAPER_ORDER_VALIDATED = "PAPER_ORDER_VALIDATED"
    PAPER_ORDER_OPEN = "PAPER_ORDER_OPEN"
    PAPER_ORDER_PARTIALLY_FILLED = "PAPER_ORDER_PARTIALLY_FILLED"
    PAPER_ORDER_FILLED = "PAPER_ORDER_FILLED"
    PAPER_ORDER_CANCELLED = "PAPER_ORDER_CANCELLED"
    PAPER_ORDER_REJECTED = "PAPER_ORDER_REJECTED"
    PAPER_ORDER_MODIFIED = "PAPER_ORDER_MODIFIED"
    PAPER_SL_TRIGGER_PENDING = "PAPER_SL_TRIGGER_PENDING"
    PAPER_SL_TRIGGERED = "PAPER_SL_TRIGGERED"
    PAPER_SL_LIMIT_OPEN = "PAPER_SL_LIMIT_OPEN"
    PAPER_SL_LIMIT_FILLED = "PAPER_SL_LIMIT_FILLED"
    PAPER_SL_LIMIT_MISSED = "PAPER_SL_LIMIT_MISSED"
    PAPER_SL_RECOVERY_MODE = "PAPER_SL_RECOVERY_MODE"
    PAPER_EXIT_OPEN = "PAPER_EXIT_OPEN"
    PAPER_EXIT_FILLED = "PAPER_EXIT_FILLED"
    PAPER_TRADE_CLOSED = "PAPER_TRADE_CLOSED"


class PaperTradeState(StrEnum):
    IDLE = "IDLE"
    PRE_ORDER_VALIDATION = "PRE_ORDER_VALIDATION"
    ENTRY_ORDER_OPEN = "ENTRY_ORDER_OPEN"
    ENTRY_PARTIALLY_FILLED = "ENTRY_PARTIALLY_FILLED"
    ENTRY_FILLED = "ENTRY_FILLED"
    PROTECTIVE_SL_BUILDING = "PROTECTIVE_SL_BUILDING"
    PROTECTIVE_SL_OPEN = "PROTECTIVE_SL_OPEN"
    TRADE_PROTECTED = "TRADE_PROTECTED"
    TRADE_ACTIVE = "TRADE_ACTIVE"
    SL_TRIGGERED = "SL_TRIGGERED"
    SL_RECOVERY_MODE = "SL_RECOVERY_MODE"
    EXIT_ORDER_OPEN = "EXIT_ORDER_OPEN"
    EXIT_FILLED = "EXIT_FILLED"
    TRADE_CLOSED = "TRADE_CLOSED"
    ERROR_LOCKED = "ERROR_LOCKED"


class PaperOrderRequest(ContractModel):
    order_role: PaperOrderRole
    tradingsymbol: str = Field(min_length=1)
    instrument_token: int = Field(gt=0)
    exchange: str = "NFO"
    segment: str = "NFO-OPT"
    instrument_type: str
    side: str
    transaction_type: TransactionType
    order_type: PaperOrderType
    product: str = "NRML"
    variety: str = "regular"
    validity: str = "DAY"
    quantity: int = Field(gt=0)
    price: float = Field(gt=0)
    trigger_price: float | None = Field(default=None, gt=0)
    protective_sl_trigger_price: float | None = Field(default=None, gt=0)
    protective_sl_limit_price: float | None = Field(default=None, gt=0)
    fill_model: PaperFillModel | None = None
    tag: str = Field(default="PAPER", max_length=20)
    notes: str | None = Field(default=None, max_length=500)

    @model_validator(mode="after")
    def validate_shape(self) -> "PaperOrderRequest":
        if self.order_type is PaperOrderType.SL and self.trigger_price is None:
            raise ValueError("SL orders require trigger_price")
        return self


class PaperOrder(ContractModel):
    paper_order_id: str
    paper_account_session_id: str
    trade_id: str | None = None
    order_role: PaperOrderRole
    tradingsymbol: str
    instrument_token: int
    exchange: str
    segment: str
    instrument_type: str
    side: str
    transaction_type: TransactionType
    order_type: PaperOrderType
    product: str
    variety: str
    validity: str
    quantity: int
    price: float
    trigger_price: float | None = None
    status: PaperOrderStatus
    filled_quantity: int = 0
    pending_quantity: int
    cancelled_quantity: int = 0
    average_price: float = 0
    created_time: datetime = Field(default_factory=utc_now)
    updated_time: datetime = Field(default_factory=utc_now)
    filled_time: datetime | None = None
    cancelled_time: datetime | None = None
    rejection_reason: str | None = None
    rejection_category: str | None = None
    modifications_used: int = 0
    fill_model: PaperFillModel = PaperFillModel.REALISTIC
    fill_source: FillSource = FillSource.NONE
    slippage_ticks: int = 0
    slippage_amount: float = 0
    slippage_reason: str | None = None
    real_fill_confidence: RealFillConfidence = RealFillConfidence.UNLIKELY
    latency_simulated: bool = True
    simulated_latency_ms: int = 0
    data_quality_at_order: float = 0
    source_mode: str = "PAPER"
    tag: str = "PAPER"
    notes: str | None = None
    protective_sl_trigger_price: float | None = None
    protective_sl_limit_price: float | None = None


class PaperFillResult(ContractModel):
    filled: bool
    partial: bool = False
    filled_quantity: int = 0
    remaining_quantity: int = 0
    average_price: float = 0
    fill_source: FillSource = FillSource.NONE
    confidence: RealFillConfidence = RealFillConfidence.UNLIKELY
    slippage_ticks: int = 0
    slippage_amount: float = 0
    reason: str
    data_quality_at_fill: float = 0
    simulated_latency_ms: int = 0
    mode: str = "PAPER"


class PaperFillCheckRequest(ContractModel):
    order: PaperOrderRequest
    tick: CanonicalTick | None = None


class PaperOrderCancelRequest(ContractModel):
    paper_order_id: str
    reason: str = "User requested paper cancellation"


class PaperOrderModifyRequest(ContractModel):
    paper_order_id: str
    price: float = Field(gt=0)
    trigger_price: float | None = Field(default=None, gt=0)


class PaperTrade(ContractModel):
    trade_id: str
    paper_account_session_id: str
    state: PaperTradeState
    tradingsymbol: str
    instrument_token: int
    side: str
    lot_size: int
    quantity: int
    open_quantity: int
    entry_order_id: str
    protective_sl_order_id: str | None = None
    exit_order_id: str | None = None
    entry_time: datetime
    exit_time: datetime | None = None
    entry_average_price: float
    exit_average_price: float | None = None
    initial_sl_trigger: float
    initial_sl_limit: float
    gross_pnl: float = 0
    charges: float = 0
    net_pnl: float = 0
    balance_before: float
    balance_after: float | None = None
    mfe: float = 0
    mae: float = 0
    modifications_used: int = 0
    fill_model: PaperFillModel
    real_fill_confidence: RealFillConfidence
    sl_limit_missed: bool = False
    sample_quality: str = "VALID"
    source_mode: str = "PAPER"
