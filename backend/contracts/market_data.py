"""Canonical Phase 4 market-data, health, and readiness contracts."""

from __future__ import annotations

from datetime import date, datetime
from enum import StrEnum
from typing import Any

from pydantic import Field

from backend.contracts.common import ContractModel
from backend.core.enums import DataQualityStatus, ModuleStatus
from backend.core.time_utils import utc_now


class MarketDataSourceMode(StrEnum):
    LIVE_ZERODHA = "LIVE_ZERODHA"
    FAKE_REPLAY = "FAKE_REPLAY"
    MANUAL_TEST = "MANUAL_TEST"
    DISABLED = "DISABLED"


class WebSocketStatus(StrEnum):
    NOT_AVAILABLE = "NOT_AVAILABLE"
    DISCONNECTED = "DISCONNECTED"
    CONNECTING = "CONNECTING"
    CONNECTED = "CONNECTED"
    RECONNECTING = "RECONNECTING"
    ERROR = "ERROR"


class MarketSessionState(StrEnum):
    PRE_MARKET = "PRE_MARKET"
    MARKET_OPEN = "MARKET_OPEN"
    MARKET_CLOSING = "MARKET_CLOSING"
    POST_MARKET = "POST_MARKET"
    MARKET_CLOSED = "MARKET_CLOSED"
    HOLIDAY = "HOLIDAY"
    WEEKEND = "WEEKEND"
    UNKNOWN_SESSION = "UNKNOWN_SESSION"


class FreshnessStatus(StrEnum):
    LIVE_FRESH = "LIVE_FRESH"
    LIVE_ACCEPTABLE = "LIVE_ACCEPTABLE"
    LIVE_DELAYED = "LIVE_DELAYED"
    LIVE_STALE_UNEXPECTED = "LIVE_STALE_UNEXPECTED"
    MARKET_PREOPEN = "MARKET_PREOPEN"
    MARKET_CLOSED_VALID = "MARKET_CLOSED_VALID"
    HOLIDAY_CLOSED_VALID = "HOLIDAY_CLOSED_VALID"
    WEEKEND_CLOSED_VALID = "WEEKEND_CLOSED_VALID"
    INSTRUMENT_ILLIQUID_BUT_DEPTH_ALIVE = "INSTRUMENT_ILLIQUID_BUT_DEPTH_ALIVE"
    CONNECTION_ALIVE_NO_TICKS = "CONNECTION_ALIVE_NO_TICKS"
    WEBSOCKET_DISCONNECTED = "WEBSOCKET_DISCONNECTED"
    EXCHANGE_TIMESTAMP_INVALID = "EXCHANGE_TIMESTAMP_INVALID"
    LOCAL_TIME_FALLBACK = "LOCAL_TIME_FALLBACK"
    API_FALLBACK_REQUIRED = "API_FALLBACK_REQUIRED"
    DATA_UNSAFE = "DATA_UNSAFE"
    UNKNOWN = "UNKNOWN"


class MarketDataQualityLabel(StrEnum):
    GOOD = "GOOD"
    USABLE_WITH_CAUTION = "USABLE_WITH_CAUTION"
    WEAK = "WEAK"
    UNSAFE = "UNSAFE"
    UNAVAILABLE = "UNAVAILABLE"


class BacklogState(StrEnum):
    NORMAL = "NORMAL"
    MILD_BACKLOG = "MILD_BACKLOG"
    SERIOUS_BACKLOG = "SERIOUS_BACKLOG"
    CRITICAL_BACKLOG = "CRITICAL_BACKLOG"
    DATA_UNSAFE = "DATA_UNSAFE"


class ConnectionHealthState(StrEnum):
    CONNECTED_HEALTHY = "CONNECTED_HEALTHY"
    CONNECTED_BUT_STALE = "CONNECTED_BUT_STALE"
    RECONNECTING = "RECONNECTING"
    DISCONNECTED = "DISCONNECTED"
    REST_ONLY_DEGRADED = "REST_ONLY_DEGRADED"
    UNSAFE = "UNSAFE"
    NO_RECONNECT = "NO_RECONNECT"


class GapType(StrEnum):
    NO_GAP = "NO_GAP"
    SMALL_GAP = "SMALL_GAP"
    WEBSOCKET_RECONNECT_GAP = "WEBSOCKET_RECONNECT_GAP"
    INSTRUMENT_SPECIFIC_GAP = "INSTRUMENT_SPECIFIC_GAP"
    MARKET_WIDE_GAP = "MARKET_WIDE_GAP"
    EXCHANGE_TIMESTAMP_GAP = "EXCHANGE_TIMESTAMP_GAP"
    LOCAL_PROCESSING_GAP = "LOCAL_PROCESSING_GAP"
    UNKNOWN_GAP = "UNKNOWN_GAP"


class WarmupStatus(StrEnum):
    NOT_REQUESTED = "NOT_REQUESTED"
    LOADING = "LOADING"
    LOADED = "LOADED"
    PARTIAL = "PARTIAL"
    FAILED = "FAILED"
    UNAVAILABLE = "UNAVAILABLE"


class DepthLevel(ContractModel):
    price: float
    quantity: int
    orders: int


class CanonicalTick(ContractModel):
    instrument_token: int | None = None
    tradingsymbol: str
    exchange: str
    segment: str | None = None
    instrument_type: str | None = None
    role: str | None = None
    last_price: float | None = None
    last_traded_quantity: int | None = None
    average_traded_price: float | None = None
    volume_traded: int | None = None
    total_buy_quantity: int | None = None
    total_sell_quantity: int | None = None
    oi: int | None = None
    oi_day_high: int | None = None
    oi_day_low: int | None = None
    day_open: float | None = None
    day_high: float | None = None
    day_low: float | None = None
    previous_close: float | None = None
    best_bid: float | None = None
    best_ask: float | None = None
    spread: float | None = None
    spread_percent: float | None = None
    depth: dict[str, tuple[DepthLevel, ...]] | None = None
    depth_updated_at: datetime | None = None
    last_trade_time: datetime | None = None
    exchange_timestamp: datetime | None = None
    local_received_timestamp: datetime | None = None
    source: str = "UNAVAILABLE"
    source_mode: MarketDataSourceMode = MarketDataSourceMode.DISABLED
    subscription_mode: str | None = None
    freshness_status: FreshnessStatus = FreshnessStatus.UNKNOWN
    sequence_number: int | None = None
    quality_score: float = Field(default=0, ge=0, le=100)
    quality_note: str | None = None

    @property
    def instrument_key(self) -> str:
        return f"{self.exchange}:{self.tradingsymbol}"


class CanonicalInstrument(ContractModel):
    instrument_token: int | None = None
    exchange_token: int | None = None
    tradingsymbol: str
    name: str | None = None
    last_price: float | None = None
    expiry: date | None = None
    strike: float | None = None
    tick_size: float | None = Field(default=None, gt=0)
    lot_size: int | None = Field(default=None, gt=0)
    instrument_type: str | None = None
    segment: str | None = None
    exchange: str
    is_active: bool = True
    is_expired: bool = False
    days_to_expiry: int | None = None
    source: str = "CANONICAL"
    instrument_master_date: date | None = None

    @property
    def instrument_key(self) -> str:
        return f"{self.exchange}:{self.tradingsymbol}"


class LatencySummary(ContractModel):
    websocket_callback_processing_ms: float = 0
    tick_receive_latency_ms: float = 0
    exchange_to_local_latency_ms: float = 0
    latest_store_update_ms: float = 0
    queue_lag_ms: float = 0
    candle_builder_lag_ms: float = 0
    strategy_decision_delay_ms: float = 0
    active_trade_exit_check_delay_ms: float = 0
    ui_render_delay_ms: float = 0
    log_write_delay_ms: float = 0
    p50_latency: float = 0
    p95_latency: float = 0
    p99_latency: float = 0
    sample_count: int = 0


class BacklogSnapshot(ContractModel):
    queue_sizes: dict[str, int] = Field(default_factory=dict)
    queue_max_sizes: dict[str, int] = Field(default_factory=dict)
    dropped_noncritical_events: int = 0
    coalesced_ticks: int = 0
    candle_queue_lag: float = 0
    audit_queue_lag: float = 0
    ui_queue_lag: float = 0
    backlog_state: BacklogState = BacklogState.NORMAL
    last_backlog_warning: str | None = None


class FreshnessSummary(ContractModel):
    session_state: MarketSessionState = MarketSessionState.UNKNOWN_SESSION
    counts: dict[str, int] = Field(default_factory=dict)
    stale_tokens: list[int] = Field(default_factory=list)


class DataQualitySummary(ContractModel):
    average_score: float = 0
    labels: dict[str, int] = Field(default_factory=dict)
    unsafe_tokens: list[int] = Field(default_factory=list)


class MarketDataConnectionHealth(ContractModel):
    state: ConnectionHealthState = ConnectionHealthState.DISCONNECTED
    internet_connected: bool | None = None
    zerodha_websocket_connected: bool = False
    zerodha_rest_reachable: bool = False
    last_tick_time: datetime | None = None
    last_order_update_time: datetime | None = None
    last_successful_rest_call_time: datetime | None = None
    reconnect_attempts: int = 0
    websocket_error_count: int = 0
    api_error_count: int = 0
    queue_lag: float = 0
    processing_lag: float = 0
    data_stale_seconds: float | None = None
    order_update_stale_seconds: float | None = None


class InstrumentDataHealth(ContractModel):
    instrument_token: int
    tradingsymbol: str
    role: str
    mode: str
    last_tick_age_ms: float | None = None
    exchange_timestamp_age_ms: float | None = None
    freshness_status: FreshnessStatus = FreshnessStatus.UNKNOWN
    data_quality_score: float = 0
    quality_label: MarketDataQualityLabel = MarketDataQualityLabel.UNAVAILABLE
    latest_price: float | None = None
    spread: float | None = None
    spread_percent: float | None = None
    depth_available: bool = False
    candle_quality: str | None = None
    gap_status: GapType = GapType.NO_GAP
    can_use_for_future_entry: bool = False
    can_use_for_future_exit: bool = False
    warnings: list[str] = Field(default_factory=list)


class MarketDataReadiness(ContractModel):
    can_start_live_data: bool = False
    can_subscribe: bool = False
    can_use_for_market_behaviour: bool = False
    can_use_for_trade_strategy: bool = False
    can_use_for_broker_execution: bool = False
    can_use_for_paper_live: bool = False
    can_use_for_real_trading: bool = False
    block_reasons: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class MarketDataStatus(ContractModel):
    module_status: ModuleStatus = ModuleStatus.READY
    data_status: DataQualityStatus = DataQualityStatus.UNAVAILABLE
    data_quality_score: float = 0
    source_mode: MarketDataSourceMode = MarketDataSourceMode.DISABLED
    websocket_status: WebSocketStatus = WebSocketStatus.NOT_AVAILABLE
    connection_health: MarketDataConnectionHealth = Field(
        default_factory=MarketDataConnectionHealth
    )
    subscription_count: int = 0
    active_subscription_count: int = 0
    latest_tick_count: int = 0
    candle_count: int = 0
    freshness_summary: FreshnessSummary = Field(default_factory=FreshnessSummary)
    data_quality_summary: DataQualitySummary = Field(default_factory=DataQualitySummary)
    backlog_state: BacklogState = BacklogState.NORMAL
    latency_summary: LatencySummary = Field(default_factory=LatencySummary)
    warmup_status: WarmupStatus = WarmupStatus.NOT_REQUESTED
    new_entries_allowed: bool = False
    new_entries_blocked: bool = True
    block_reasons: list[str] = Field(default_factory=lambda: ["Market data source is disabled."])
    message: str = "Phase 4 market-data engine is idle."
    generated_at: datetime = Field(default_factory=utc_now)


class ReplayTickRequest(ContractModel):
    instrument_token: int
    last_price: float = Field(gt=0)
    volume_traded: int | None = Field(default=None, ge=0)
    oi: int | None = Field(default=None, ge=0)
    best_bid: float | None = Field(default=None, gt=0)
    best_ask: float | None = Field(default=None, gt=0)
    exchange_timestamp: datetime | None = None
    last_trade_time: datetime | None = None


class DataHealthSnapshot(ContractModel):
    status: MarketDataStatus
    readiness: MarketDataReadiness
    instruments: list[InstrumentDataHealth]
    subscriptions: list[dict[str, Any]]
    generated_at: datetime = Field(default_factory=utc_now)
