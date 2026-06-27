"""Required-field rules shared by detection, mapping, and validation."""

from backend.contracts.schema import FileType

REQUIRED_FIELDS: dict[FileType, set[str]] = {
    FileType.CANDLE_DATA: {"timestamp", "open", "high", "low", "close"},
    FileType.TICK_DATA: {"last_price"},
    FileType.INSTRUMENT_MASTER: {
        "instrument_token",
        "tradingsymbol",
        "tick_size",
        "lot_size",
        "instrument_type",
        "segment",
        "exchange",
    },
    FileType.ORDER_DATA: {
        "tradingsymbol",
        "transaction_type",
        "order_type",
        "quantity",
        "status",
    },
    FileType.TRADE_RESULT_DATA: {
        "trade_id",
        "mode",
        "side",
        "tradingsymbol",
        "quantity",
        "entry_time",
        "exit_time",
        "gross_pnl",
        "net_pnl",
    },
    FileType.FII_DII_DATA: {"category", "timestamp", "buy_value", "sell_value"},
    FileType.UNKNOWN: set(),
}


def required_fields(file_type: FileType) -> set[str]:
    return set(REQUIRED_FIELDS[file_type])
