"""Canonical candle/result contracts and Phase 6 backtest domain models."""

from datetime import date, datetime
from enum import StrEnum
from typing import Any

from pydantic import Field, model_validator

from backend.contracts.common import ContractModel
from backend.core.enums import AppMode, DataQualityStatus, ModuleStatus, TradeSide
from backend.core.time_utils import utc_now


class CanonicalCandle(ContractModel):
    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: int | None = None
    oi: int | None = None
    instrument_token: int | None = None
    tradingsymbol: str
    exchange: str
    segment: str | None = None
    instrument_type: str | None = None
    timeframe: str
    source: str
    source_file: str | None = None
    data_quality: DataQualityStatus = DataQualityStatus.UNAVAILABLE
    candle_quality: str = "UNVALIDATED"
    is_repaired: bool = False
    has_gap: bool = False
    mapping_confidence: float = 0
    bid: float | None = None
    ask: float | None = None
    spread: float | None = None
    spread_percent: float | None = None
    best_bid: float | None = None
    best_ask: float | None = None
    depth: dict[str, object] | None = None
    vwap: float | None = None
    average_traded_price: float | None = None
    last_trade_time: datetime | None = None
    exchange_timestamp: datetime | None = None
    local_received_timestamp: datetime | None = None


class CanonicalTradeResult(ContractModel):
    trade_id: str
    session_id: str | None = None
    mode: AppMode
    trade_style: str | None = None
    market_playbook: str | None = None
    entry_type: str | None = None
    trade_thesis: str | None = None
    side: TradeSide = TradeSide.NONE
    tradingsymbol: str
    lots: int = 0
    lot_size: int = 0
    quantity: int = 0
    entry_time: datetime | None = None
    entry_order_type: str | None = None
    entry_limit_price: float | None = None
    entry_fill_price: float | None = None
    entry_average_price: float | None = None
    entry_filled_quantity: int = 0
    entry_fill_source: str | None = None
    entry_slippage: float | None = None
    initial_sl_trigger: float | None = None
    initial_sl_limit: float | None = None
    sl_buffer: float | None = None
    exit_time: datetime | None = None
    exit_order_type: str | None = None
    exit_limit_price: float | None = None
    exit_fill_price: float | None = None
    exit_average_price: float | None = None
    exit_reason: str | None = None
    exit_source: str | None = None
    gross_pnl: float | None = None
    charges: float | None = None
    net_pnl: float | None = None
    balance_before: float | None = None
    balance_after: float | None = None
    mfe: float | None = None
    mae: float | None = None
    mfe_R: float | None = None
    mae_R: float | None = None
    trade_quality_grade: str = "NO_TRADE"
    premium_response: str | None = None
    time_stop_status: str | None = None
    data_quality_at_entry: DataQualityStatus = DataQualityStatus.UNAVAILABLE
    data_quality_at_exit: DataQualityStatus = DataQualityStatus.UNAVAILABLE
    modifications_used: int = 0
    fill_model: str | None = None
    sample_quality: str = "UNVALIDATED"
    remarks: list[str] = Field(default_factory=list)


class BacktestingStatus(ContractModel):
    module_status: ModuleStatus = ModuleStatus.READY
    available: bool = True
    dataset_count: int = 0
    run_count: int = 0
    last_backtest_status: str | None = None
    real_trading_locked: bool = True
    paper_state_isolated: bool = True
    warnings: list[str] = Field(default_factory=list)
    message: str = "Phase 6 historical backtesting engine is ready."


class BacktestStatus(StrEnum):
    NOT_STARTED = "NOT_STARTED"
    VALIDATING_DATA = "VALIDATING_DATA"
    READY = "READY"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    COMPLETED_WITH_WARNINGS = "COMPLETED_WITH_WARNINGS"
    FAILED = "FAILED"
    BLOCKED = "BLOCKED"


class BacktestDataSourceType(StrEnum):
    UPLOADED_CANONICAL_CSV = "UPLOADED_CANONICAL_CSV"
    ZERODHA_HISTORICAL = "ZERODHA_HISTORICAL"


class BacktestInstrumentRole(StrEnum):
    NIFTY_FUTURES_PRIMARY = "NIFTY_FUTURES_PRIMARY"
    NIFTY_SPOT_CONTEXT = "NIFTY_SPOT_CONTEXT"
    BANKNIFTY_CONTEXT = "BANKNIFTY_CONTEXT"
    SELECTED_CE_EXECUTION = "SELECTED_CE_EXECUTION"
    SELECTED_PE_EXECUTION = "SELECTED_PE_EXECUTION"
    FII_DII_CONTEXT = "FII_DII_CONTEXT"
    GLOBAL_CONTEXT = "GLOBAL_CONTEXT"
    OTHER_CONTEXT = "OTHER_CONTEXT"


class StrategyAdapterType(StrEnum):
    MODULE_1_2_REAL = "MODULE_1_2_REAL"
    FIXTURE_TEST_ONLY = "FIXTURE_TEST_ONLY"
    MANUAL_SIGNAL_FILE = "MANUAL_SIGNAL_FILE"
    DISABLED = "DISABLED"


class IntrabarAssumption(StrEnum):
    CONSERVATIVE = "CONSERVATIVE"
    REALISTIC = "REALISTIC"
    OPTIMISTIC = "OPTIMISTIC"
    OHLC_ONLY_CONSERVATIVE = "OHLC_ONLY_CONSERVATIVE"
    TICK_REPLAY_IF_AVAILABLE = "TICK_REPLAY_IF_AVAILABLE"


class SameCandleRule(StrEnum):
    BLOCK_SAME_CANDLE_EXIT = "BLOCK_SAME_CANDLE_EXIT"
    CONSERVATIVE_ADVERSE_FIRST = "CONSERVATIVE_ADVERSE_FIRST"
    ALLOW_WITH_TICK_DATA_ONLY = "ALLOW_WITH_TICK_DATA_ONLY"
    OPTIMISTIC_FAVORABLE_FIRST = "OPTIMISTIC_FAVORABLE_FIRST"


class BacktestFillModel(StrEnum):
    CONSERVATIVE = "CONSERVATIVE"
    REALISTIC = "REALISTIC"
    OPTIMISTIC = "OPTIMISTIC"


class BacktestDataset(ContractModel):
    dataset_id: str
    file_name: str
    file_type: str
    instrument_role: BacktestInstrumentRole
    instrument_token: int | None = None
    tradingsymbol: str
    exchange: str
    segment: str | None = None
    instrument_type: str | None = None
    timeframe: str
    row_count: int
    start_time: datetime
    end_time: datetime
    schema_version: str
    mapping_profile_id: str | None = None
    validation_report_id: str | None = None
    data_quality_score: float = Field(ge=0, le=100)
    timezone: str = "Asia/Kolkata"
    source: BacktestDataSourceType
    normalized_records_count: int
    missing_required_fields: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)
    loaded_at: datetime = Field(default_factory=utc_now)
    lot_size: int | None = Field(default=None, gt=0)
    tick_size: float | None = Field(default=None, gt=0)
    expiry: date | None = None
    strike: float | None = None


class BacktestDatasetRegisterRequest(ContractModel):
    dataset_id: str | None = None
    file_name: str
    file_type: str = "CANDLE_DATA"
    instrument_role: BacktestInstrumentRole
    tradingsymbol: str
    exchange: str
    segment: str | None = None
    instrument_type: str | None = None
    instrument_token: int | None = None
    timeframe: str = "1m"
    schema_version: str = "tradeplus_canonical_v1"
    mapping_profile_id: str | None = None
    validation_report_id: str | None = None
    data_quality_score: float = Field(default=100, ge=0, le=100)
    source: BacktestDataSourceType = BacktestDataSourceType.UPLOADED_CANONICAL_CSV
    records: list[CanonicalCandle]
    lot_size: int | None = Field(default=None, gt=0)
    tick_size: float | None = Field(default=None, gt=0)
    expiry: date | None = None
    strike: float | None = None

    @model_validator(mode="after")
    def validate_dataset_shape(self) -> "BacktestDatasetRegisterRequest":
        if not self.records:
            raise ValueError("Backtest dataset requires canonical candle records")
        return self


class AlignmentReport(ContractModel):
    timestamp_alignment_score: float = Field(ge=0, le=100)
    total_timestamps: int
    aligned_timestamps: int
    missing_context_candles: int
    missing_execution_candles: int
    forward_fill_used: int = 0
    nearest_previous_context_used: int = 0
    invalid_trade_samples: int = 0
    skipped_decision_points: int = 0
    alignment_warnings: list[str] = Field(default_factory=list)
    alignment_errors: list[str] = Field(default_factory=list)
    dataset_time_ranges: dict[str, dict[str, datetime]] = Field(default_factory=dict)
    generated_at: datetime = Field(default_factory=utc_now)


class BacktestAlignmentRequest(ContractModel):
    dataset_ids: list[str] = Field(min_length=1)


class HistoricalDecisionContext(ContractModel):
    decision_time: datetime
    visible_futures_history: tuple[CanonicalCandle, ...] = ()
    visible_spot_history: tuple[CanonicalCandle, ...] = ()
    visible_banknifty_history: tuple[CanonicalCandle, ...] = ()
    visible_selected_ce_history: tuple[CanonicalCandle, ...] = ()
    visible_selected_pe_history: tuple[CanonicalCandle, ...] = ()
    latest_futures_candle: CanonicalCandle | None = None
    latest_spot_candle: CanonicalCandle | None = None
    latest_banknifty_candle: CanonicalCandle | None = None
    latest_selected_ce_candle: CanonicalCandle | None = None
    latest_selected_pe_candle: CanonicalCandle | None = None
    context_quality: float = 0
    execution_data_available: bool = False
    warnings: list[str] = Field(default_factory=list)


class FixtureSignal(ContractModel):
    timestamp: datetime
    side: TradeSide
    action: str = "ENTRY"
    entry_limit_price: float = Field(gt=0)
    sl_trigger_price: float = Field(gt=0)
    sl_limit_price: float = Field(gt=0)
    target_limit_price: float = Field(gt=0)
    lots: int = Field(default=1, ge=1)
    reason: str = "Deterministic TEST_ONLY fixture signal"


class BacktestRunRequest(ContractModel):
    dataset_ids: list[str] = Field(min_length=1)
    strategy_adapter: StrategyAdapterType = StrategyAdapterType.MODULE_1_2_REAL
    initial_balance: float = Field(default=100000, gt=0)
    selected_lots: int = Field(default=1, ge=1)
    selected_ce_contract: str | None = None
    selected_pe_contract: str | None = None
    fill_model: BacktestFillModel = BacktestFillModel.REALISTIC
    intrabar_assumption: IntrabarAssumption = IntrabarAssumption.CONSERVATIVE
    same_candle_rule: SameCandleRule = SameCandleRule.CONSERVATIVE_ADVERSE_FIRST
    charges_enabled: bool = True
    use_uploaded_indicators: bool = False
    fixture_signals: list[FixtureSignal] = Field(default_factory=list)
    config_options: dict[str, Any] = Field(default_factory=dict)


class BacktestSession(ContractModel):
    backtest_id: str
    created_at: datetime = Field(default_factory=utc_now)
    started_at: datetime | None = None
    completed_at: datetime | None = None
    status: BacktestStatus = BacktestStatus.NOT_STARTED
    app_version: str = "0.6.0"
    schema_version: str = "tradeplus_canonical_v1"
    strategy_adapter_name: str
    strategy_adapter_type: StrategyAdapterType
    data_source_type: str
    dataset_ids: list[str]
    config_snapshot: dict[str, Any]
    initial_balance: float
    final_balance: float | None = None
    selected_mode: str = "BACKTEST"
    selected_lots: int
    selected_ce_contract: str | None = None
    selected_pe_contract: str | None = None
    fill_model: BacktestFillModel
    intrabar_assumption: IntrabarAssumption
    same_candle_rule: SameCandleRule
    charges_model: str = "ZERODHA_LIKE_ESTIMATE"
    slippage_model: str = "TICK_BASED_ESTIMATE"
    execution_time_ms: float = 0
    total_rows_processed: int = 0
    total_decision_points: int = 0
    total_trades: int = 0
    total_skipped_setups: int = 0
    total_missed_trades: int = 0
    total_invalid_samples: int = 0
    total_no_lookahead_violations: int = 0
    report_folder: str | None = None
    warnings: list[str] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)
