"""Historical backtest order, trade, and evidence contracts."""

from datetime import datetime
from enum import StrEnum
from typing import Any

from pydantic import Field

from backend.contracts.backtesting import (
    BacktestFillModel,
    IntrabarAssumption,
    SameCandleRule,
    StrategyAdapterType,
)
from backend.contracts.common import ContractModel
from backend.core.enums import TradeSide
from backend.core.time_utils import utc_now


class BacktestOrderStatus(StrEnum):
    BACKTEST_ORDER_REQUESTED = "BACKTEST_ORDER_REQUESTED"
    BACKTEST_ORDER_VALIDATED = "BACKTEST_ORDER_VALIDATED"
    BACKTEST_ORDER_OPEN = "BACKTEST_ORDER_OPEN"
    BACKTEST_ORDER_PARTIALLY_FILLED = "BACKTEST_ORDER_PARTIALLY_FILLED"
    BACKTEST_ORDER_FILLED = "BACKTEST_ORDER_FILLED"
    BACKTEST_ORDER_CANCELLED = "BACKTEST_ORDER_CANCELLED"
    BACKTEST_ORDER_REJECTED = "BACKTEST_ORDER_REJECTED"
    BACKTEST_SL_TRIGGER_PENDING = "BACKTEST_SL_TRIGGER_PENDING"
    BACKTEST_SL_TRIGGERED = "BACKTEST_SL_TRIGGERED"
    BACKTEST_SL_LIMIT_OPEN = "BACKTEST_SL_LIMIT_OPEN"
    BACKTEST_SL_LIMIT_FILLED = "BACKTEST_SL_LIMIT_FILLED"
    BACKTEST_SL_LIMIT_MISSED = "BACKTEST_SL_LIMIT_MISSED"
    BACKTEST_SL_RECOVERY_MODE = "BACKTEST_SL_RECOVERY_MODE"
    BACKTEST_EXIT_OPEN = "BACKTEST_EXIT_OPEN"
    BACKTEST_EXIT_FILLED = "BACKTEST_EXIT_FILLED"


class BacktestOrderRole(StrEnum):
    ENTRY = "ENTRY"
    PROTECTIVE_SL = "PROTECTIVE_SL"
    TARGET_EXIT = "TARGET_EXIT"
    STRATEGY_EXIT = "STRATEGY_EXIT"
    TIME_STOP_EXIT = "TIME_STOP_EXIT"
    EMERGENCY_EXIT = "EMERGENCY_EXIT"
    SQUARE_OFF_EXIT = "SQUARE_OFF_EXIT"


class BacktestFillSource(StrEnum):
    OHLC_TOUCH = "OHLC_TOUCH"
    BID_ASK_CANDLE = "BID_ASK_CANDLE"
    DEPTH_REPLAY = "DEPTH_REPLAY"
    TICK_REPLAY = "TICK_REPLAY"
    LTP_ASSUMPTION = "LTP_ASSUMPTION"
    MANUAL_SIGNAL = "MANUAL_SIGNAL"
    UNKNOWN = "UNKNOWN"


class BacktestSampleQuality(StrEnum):
    VALID_SAMPLE = "VALID_SAMPLE"
    INVALID_SAMPLE_DATA_ISSUE = "INVALID_SAMPLE_DATA_ISSUE"
    INVALID_SAMPLE_LOOKAHEAD = "INVALID_SAMPLE_LOOKAHEAD"
    INVALID_SAMPLE_AMBIGUOUS_SAME_CANDLE = "INVALID_SAMPLE_AMBIGUOUS_SAME_CANDLE"
    INVALID_SAMPLE_MISSING_EXECUTION_CANDLE = "INVALID_SAMPLE_MISSING_EXECUTION_CANDLE"
    INVALID_SAMPLE_FORWARD_FILLED_EXECUTION = "INVALID_SAMPLE_FORWARD_FILLED_EXECUTION"
    INVALID_SAMPLE_STALE_CONTEXT = "INVALID_SAMPLE_STALE_CONTEXT"
    INVALID_SAMPLE_MANUAL_SIGNAL_ONLY = "INVALID_SAMPLE_MANUAL_SIGNAL_ONLY"
    INVALID_SAMPLE_SIMULATION_ERROR = "INVALID_SAMPLE_SIMULATION_ERROR"


class BacktestOrder(ContractModel):
    backtest_order_id: str
    backtest_id: str
    trade_id: str | None = None
    order_role: BacktestOrderRole
    tradingsymbol: str
    instrument_token: int | None = None
    exchange: str = "NFO"
    segment: str = "NFO-OPT"
    instrument_type: str
    side: TradeSide
    transaction_type: str
    order_type: str
    product: str = "NRML"
    variety: str = "regular"
    quantity: int
    price: float
    trigger_price: float | None = None
    status: BacktestOrderStatus
    filled_quantity: int = 0
    pending_quantity: int = 0
    cancelled_quantity: int = 0
    average_price: float = 0
    created_time: datetime
    updated_time: datetime
    filled_time: datetime | None = None
    cancelled_time: datetime | None = None
    rejection_reason: str | None = None
    rejection_category: str | None = None
    modifications_used: int = 0
    fill_model: BacktestFillModel
    fill_source: BacktestFillSource = BacktestFillSource.UNKNOWN
    slippage_ticks: int = 0
    slippage_amount: float = 0
    slippage_reason: str | None = None
    intrabar_assumption: IntrabarAssumption
    same_candle_rule_used: SameCandleRule
    sample_quality: BacktestSampleQuality = BacktestSampleQuality.VALID_SAMPLE
    data_quality_at_order: float = 0
    source_mode: str = "BACKTEST"
    tag: str = "BACKTEST"
    notes: str | None = None


class BacktestTrade(ContractModel):
    backtest_id: str
    trade_id: str
    strategy_adapter_name: str
    strategy_adapter_type: StrategyAdapterType
    side: TradeSide
    tradingsymbol: str
    lots: int
    lot_size: int
    quantity: int
    entry_time: datetime
    entry_limit_price: float
    entry_average_price: float
    entry_filled_quantity: int
    entry_fill_source: BacktestFillSource
    initial_sl_trigger: float
    initial_sl_limit: float
    target_limit_price: float
    exit_time: datetime
    exit_average_price: float
    exit_reason: str
    exit_source: BacktestFillSource
    gross_pnl: float
    charges: float
    net_pnl: float
    balance_before: float
    balance_after: float
    mfe: float = 0
    mae: float = 0
    time_in_trade_seconds: float = 0
    intrabar_assumption: IntrabarAssumption
    same_candle_rule: SameCandleRule
    same_candle_ambiguous: bool = False
    same_candle_resolution: str | None = None
    data_quality_at_entry: float = 0
    data_quality_at_exit: float = 0
    alignment_quality: float = 0
    no_lookahead_status: str = "CLEAN"
    sample_quality: BacktestSampleQuality = BacktestSampleQuality.VALID_SAMPLE
    sl_limit_missed: bool = False
    remarks: list[str] = Field(default_factory=list)


class SkippedSetup(ContractModel):
    skipped_setup_id: str
    timestamp: datetime
    reason_category: str
    reason: str
    side: TradeSide = TradeSide.NONE
    tradingsymbol: str | None = None
    sample_quality: BacktestSampleQuality
    snapshots: dict[str, Any] = Field(default_factory=dict)


class MissedTrade(ContractModel):
    missed_trade_id: str
    timestamp: datetime
    side: TradeSide
    tradingsymbol: str
    intended_entry_price: float
    available_ohlc: dict[str, float]
    fill_model: BacktestFillModel
    miss_reason: str
    setup_expired: bool = True
    next_possible_fill_time: datetime | None = None
    would_have_been_profitable_later: bool | None = None
    warning: str = "Post-analysis only; this never changes the historical decision."


class InvalidSample(ContractModel):
    invalid_sample_id: str
    timestamp: datetime
    sample_quality: BacktestSampleQuality
    reason: str
    trade_id: str | None = None


class BacktestAccount(ContractModel):
    backtest_id: str
    initial_balance: float
    current_balance: float
    available_balance: float
    blocked_premium: float = 0
    realized_pnl: float = 0
    unrealized_pnl: float = 0
    gross_pnl: float = 0
    charges: float = 0
    net_pnl: float = 0
    max_drawdown: float = 0
    max_profit_seen: float = 0
    max_loss_seen: float = 0
    trades_taken: int = 0
    trades_skipped_affordability: int = 0
    last_updated_at: datetime = Field(default_factory=utc_now)
