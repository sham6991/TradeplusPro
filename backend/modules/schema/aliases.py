"""Configurable aliases for canonical fields."""

import re

ALIASES: dict[str, list[str]] = {
    "timestamp": [
        "date",
        "datetime",
        "timestamp",
        "time",
        "candle_time",
        "candle datetime",
        "candle date",
    ],
    "open": ["open", "open_price", "o"],
    "high": ["high", "high_price", "h"],
    "low": ["low", "low_price", "l"],
    "close": ["close", "close_price", "ltp", "last", "last_price", "c"],
    "volume": ["volume", "vol", "traded_volume", "volume_traded"],
    "oi": ["oi", "open_interest", "open interest"],
    "bid": ["bid", "best_bid"],
    "ask": ["ask", "best_ask"],
    "best_bid": ["best_bid", "bid"],
    "best_ask": ["best_ask", "ask"],
    "spread": ["spread", "bid_ask_spread"],
    "tradingsymbol": [
        "tradingsymbol",
        "trading_symbol",
        "symbol",
        "ticker",
        "instrument",
        "contract",
    ],
    "instrument_token": ["instrument_token", "token", "instrumentToken"],
    "exchange_token": ["exchange_token", "exchangeToken"],
    "expiry": ["expiry", "expiry_date", "expiration"],
    "strike": ["strike", "strike_price"],
    "tick_size": ["tick_size", "ticksize", "tick"],
    "lot_size": ["lot_size", "lotsize", "lot"],
    "ema_20": ["ema20", "ema_20", "MA (20,ema,0)", "ma 20 ema", "ma_20_ema"],
    "ema_50": ["ema50", "ema_50", "MA (50,ema,0)", "ma 50 ema", "ma_50_ema"],
    "rsi_14": ["rsi", "rsi_14", "RSI (14)", "rsi (14)"],
    "atr_14": ["atr", "atr_14", "ATR (14)"],
    "vwap": ["vwap"],
    "last_price": ["last_price", "ltp", "last"],
    "exchange_timestamp": ["exchange_timestamp", "timestamp", "exchange_time"],
    "local_received_timestamp": ["local_received_timestamp", "received_at"],
    "order_id": ["order_id", "id"],
    "trade_id": ["trade_id"],
    "transaction_type": ["transaction_type", "side", "buy_sell"],
    "order_type": ["order_type"],
    "quantity": ["quantity", "qty"],
    "status": ["status", "order_status"],
    "broker_order_id": ["broker_order_id", "exchange_order_id"],
    "paper_order_id": ["paper_order_id"],
    "backtest_order_id": ["backtest_order_id"],
    "gross_pnl": ["gross_pnl", "gross pnl"],
    "charges": ["charges", "fees"],
    "net_pnl": ["net_pnl", "net pnl"],
    "mode": ["mode"],
    "side": ["side", "trade_side"],
    "entry_time": ["entry_time", "entry timestamp"],
    "exit_time": ["exit_time", "exit timestamp"],
    "category": ["category", "participant"],
    "buy_value": ["buy_value", "buy value"],
    "sell_value": ["sell_value", "sell value"],
    "net_value": ["net_value", "net value"],
}

INDICATOR_FIELDS = {
    "ema_9",
    "ema_20",
    "ema_50",
    "ema_200",
    "sma_20",
    "sma_50",
    "rsi_14",
    "atr_14",
    "adx_14",
    "vwap",
    "supertrend",
    "volume_sma_10",
    "volume_ratio",
    "candle_body_percent",
    "upper_wick_percent",
    "lower_wick_percent",
    "close_position_in_range",
}


def normalize_column_name(value: str) -> str:
    value = value.strip().casefold()
    value = re.sub(r"[_\-]+", " ", value)
    return re.sub(r"\s+", " ", value)


def alias_lookup() -> dict[str, set[str]]:
    return {
        field: {normalize_column_name(field), *(normalize_column_name(alias) for alias in aliases)}
        for field, aliases in ALIASES.items()
    }
