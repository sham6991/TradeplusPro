"""Inspectable canonical field registry."""

from typing import Any

from backend.contracts.schema import (
    CanonicalFieldDefinition,
    SchemaCategory,
    SchemaRegistrySnapshot,
)
from backend.modules.schema.aliases import ALIASES, INDICATOR_FIELDS

_FIELDS: dict[SchemaCategory, list[str]] = {
    SchemaCategory.CANDLE: [
        "timestamp",
        "open",
        "high",
        "low",
        "close",
        "volume",
        "oi",
        "bid",
        "ask",
        "spread",
        "spread_percent",
        "best_bid",
        "best_ask",
        "depth",
        "instrument_token",
        "tradingsymbol",
        "exchange",
        "segment",
        "instrument_type",
        "timeframe",
        "source",
        "source_file",
        "data_quality",
        "candle_quality",
        "is_repaired",
        "has_gap",
        "mapping_confidence",
    ],
    SchemaCategory.TICK: [
        "instrument_token",
        "tradingsymbol",
        "exchange",
        "segment",
        "instrument_type",
        "last_price",
        "last_traded_quantity",
        "average_traded_price",
        "volume_traded",
        "total_buy_quantity",
        "total_sell_quantity",
        "oi",
        "oi_day_high",
        "oi_day_low",
        "day_open",
        "day_high",
        "day_low",
        "previous_close",
        "best_bid",
        "best_ask",
        "spread",
        "spread_percent",
        "depth",
        "last_trade_time",
        "exchange_timestamp",
        "local_received_timestamp",
        "source",
        "subscription_mode",
        "freshness_status",
        "quality_score",
    ],
    SchemaCategory.INSTRUMENT: [
        "instrument_token",
        "exchange_token",
        "tradingsymbol",
        "name",
        "last_price",
        "expiry",
        "strike",
        "tick_size",
        "lot_size",
        "instrument_type",
        "segment",
        "exchange",
        "is_active",
        "is_expired",
        "days_to_expiry",
        "source",
        "instrument_master_date",
    ],
    SchemaCategory.ORDER: [
        "order_id",
        "paper_order_id",
        "backtest_order_id",
        "broker_order_id",
        "trade_id",
        "order_role",
        "tradingsymbol",
        "instrument_token",
        "exchange",
        "transaction_type",
        "order_type",
        "product",
        "variety",
        "quantity",
        "price",
        "trigger_price",
        "status",
        "filled_quantity",
        "pending_quantity",
        "cancelled_quantity",
        "average_price",
        "created_time",
        "updated_time",
        "filled_time",
        "cancelled_time",
        "rejection_reason",
        "tag",
        "modifications_used",
        "source_mode",
    ],
    SchemaCategory.TRADE_RESULT: [
        "trade_id",
        "session_id",
        "mode",
        "trade_style",
        "market_playbook",
        "entry_type",
        "trade_thesis",
        "side",
        "tradingsymbol",
        "lots",
        "lot_size",
        "quantity",
        "entry_time",
        "entry_order_type",
        "entry_limit_price",
        "entry_fill_price",
        "entry_average_price",
        "entry_filled_quantity",
        "entry_fill_source",
        "entry_slippage",
        "initial_sl_trigger",
        "initial_sl_limit",
        "sl_buffer",
        "exit_time",
        "exit_order_type",
        "exit_limit_price",
        "exit_fill_price",
        "exit_average_price",
        "exit_reason",
        "exit_source",
        "gross_pnl",
        "charges",
        "net_pnl",
        "balance_before",
        "balance_after",
        "mfe",
        "mae",
        "mfe_R",
        "mae_R",
        "trade_quality_grade",
        "premium_response",
        "time_stop_status",
        "data_quality_at_entry",
        "data_quality_at_exit",
        "modifications_used",
        "fill_model",
        "sample_quality",
        "remarks",
    ],
    SchemaCategory.INDICATOR: sorted(INDICATOR_FIELDS),
    SchemaCategory.METADATA: [
        "schema_version",
        "source",
        "source_file",
        "mapping_confidence",
        "raw_extra_fields",
    ],
}

_FLOAT_FIELDS = {
    "open",
    "high",
    "low",
    "close",
    "last_price",
    "strike",
    "tick_size",
    "price",
    "trigger_price",
    "average_price",
    "gross_pnl",
    "charges",
    "net_pnl",
    "best_bid",
    "best_ask",
    "spread",
    "spread_percent",
    *INDICATOR_FIELDS,
}
_INTEGER_FIELDS = {
    "volume",
    "oi",
    "instrument_token",
    "exchange_token",
    "lot_size",
    "quantity",
    "filled_quantity",
    "pending_quantity",
    "cancelled_quantity",
    "modifications_used",
}
_DATETIME_FIELDS = {
    "timestamp",
    "last_trade_time",
    "exchange_timestamp",
    "local_received_timestamp",
    "entry_time",
    "exit_time",
    "created_time",
    "updated_time",
    "filled_time",
    "cancelled_time",
}


def _data_type(field: str) -> str:
    if field in _FLOAT_FIELDS:
        return "float"
    if field in _INTEGER_FIELDS:
        return "integer"
    if field in _DATETIME_FIELDS:
        return "datetime"
    if field in {"is_active", "is_expired", "is_repaired", "has_gap"}:
        return "boolean"
    return "string"


def _definition(category: SchemaCategory, field: str) -> CanonicalFieldDefinition:
    required_for: list[str] = []
    if category is SchemaCategory.CANDLE and field in {"timestamp", "open", "high", "low", "close"}:
        required_for = ["CANDLE_BACKTEST", "OHLC_VALIDATION"]
    elif category is SchemaCategory.TICK and field == "last_price":
        required_for = ["TICK_DATA"]
    elif category is SchemaCategory.INSTRUMENT and field in {
        "instrument_token",
        "tradingsymbol",
        "tick_size",
        "lot_size",
        "instrument_type",
        "segment",
        "exchange",
    }:
        required_for = ["PAPER_TRADING", "REAL_TRADING"]
    return CanonicalFieldDefinition(
        field_name=field,
        display_name=field.replace("_", " ").title(),
        category=category,
        data_type=_data_type(field),
        required_for=required_for,
        description=f"Canonical {category.value.lower()} field: {field}.",
        aliases=ALIASES.get(field, [field]),
        validation_rule=(
            "must be numeric and greater than zero"
            if field in {"open", "high", "low", "close", "tick_size", "lot_size"}
            else None
        ),
        example_value=_example_value(field),
        notes=(
            ["Uploaded indicators require confirmation and are not trusted for calculations."]
            if category is SchemaCategory.INDICATOR
            else []
        ),
    )


def _example_value(field: str) -> Any:
    if field in _DATETIME_FIELDS:
        return "2026-06-19T09:15:00+05:30"
    if field in _FLOAT_FIELDS:
        return 100.5
    if field in _INTEGER_FIELDS:
        return 75
    return field.upper()


def get_registry() -> SchemaRegistrySnapshot:
    fields = [
        _definition(category, field) for category, names in _FIELDS.items() for field in names
    ]
    return SchemaRegistrySnapshot(categories=_FIELDS, fields=fields)


def category_fields(category: SchemaCategory) -> list[str]:
    return list(_FIELDS[category])
