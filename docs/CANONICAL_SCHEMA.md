# Canonical Schema

Schema version: `tradeplus_canonical_v1`

All external rows must be mapped, normalized, and validated before future strategy, paper,
backtest, or broker modules can consume them. Raw CSV and Zerodha field names stop at adapters.

## Candle

Required: `timestamp`, `open`, `high`, `low`, `close`. Strongly recommended: `volume`,
`tradingsymbol`, `instrument_type`, and `timeframe`. Optional fields include OI, bid/ask, spread,
depth, VWAP, provider timestamps, source metadata, quality, gap, repair, and mapping confidence.
Timestamps normalize to `Asia/Kolkata`; OHLC values must be positive and internally consistent.

## Tick

Defines instrument identity, LTP, last quantity, average price, volume, total buy/sell quantity,
OI and day OI extrema, day OHLC, best bid/ask, spread, depth, trade/exchange/local timestamps,
source, subscription mode, freshness, and quality. Phase 2 performs no live subscription.

## Instrument

Defines provider tokens, stable `exchange:tradingsymbol` identity, name, price, expiry, strike,
tick size, lot size, type, segment, exchange, activity/expiry state, source, and master date.
Paper/real execution remains blocked when tick size, lot size, or required derivative metadata is
missing.

## Order

Uses shared IDs (`order_id`, `paper_order_id`, `backtest_order_id`, `broker_order_id`), `trade_id`,
role, instrument, side, type, product, variety, quantities, prices, status, timestamps, rejection,
tag, modification count, and source mode. Roles are ENTRY, PROTECTIVE_SL, TARGET_EXIT,
STRATEGY_EXIT, EMERGENCY_EXIT, and SQUARE_OFF_EXIT. Phase 2 validates names only.

## Trade result

Defines shared mode/thesis/instrument identity, entry/risk/exit fields, gross P&L, charges, net P&L,
balances, MFE/MAE and R values, quality, premium response, data quality, modifications, fill model,
sample quality, and remarks. Phase 2 calculates none of these values.

## Indicators

Canonical names are `ema_9`, `ema_20`, `ema_50`, `ema_200`, `sma_20`, `sma_50`, `rsi_14`,
`atr_14`, `adx_14`, `vwap`, `supertrend`, `volume_sma_10`, `volume_ratio`,
`candle_body_percent`, `upper_wick_percent`, `lower_wick_percent`, and
`close_position_in_range`. Uploaded indicators require confirmation and
`use_uploaded_indicators=false`; future internal recalculation is reserved.

The complete inspectable registry is available at `/api/schema/registry`.
