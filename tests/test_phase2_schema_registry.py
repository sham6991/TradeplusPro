from backend.contracts.schema import SCHEMA_VERSION, SchemaCategory
from backend.modules.schema.registry import get_registry


def test_schema_registry_has_version() -> None:
    registry = get_registry()
    assert registry.schema_version == SCHEMA_VERSION == "tradeplus_canonical_v1"


def test_candle_required_fields_exist() -> None:
    fields = set(get_registry().categories[SchemaCategory.CANDLE])
    assert {"timestamp", "open", "high", "low", "close"} <= fields


def test_tick_schema_fields_exist() -> None:
    fields = set(get_registry().categories[SchemaCategory.TICK])
    assert {"last_price", "best_bid", "best_ask", "exchange_timestamp"} <= fields


def test_instrument_required_fields_exist() -> None:
    fields = set(get_registry().categories[SchemaCategory.INSTRUMENT])
    assert {"instrument_token", "tradingsymbol", "tick_size", "lot_size", "expiry"} <= fields


def test_order_and_trade_result_shared_names() -> None:
    registry = get_registry().categories
    assert {
        "broker_order_id",
        "paper_order_id",
        "backtest_order_id",
        "trade_id",
    } <= set(registry[SchemaCategory.ORDER])
    assert {"gross_pnl", "charges", "net_pnl"} <= set(registry[SchemaCategory.TRADE_RESULT])
