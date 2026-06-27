# Backtest No-Lookahead

`BacktestHistoricalClock` creates a context at historical time T containing only rows with
timestamps `<= T`. Before adapter evaluation, `NoLookaheadGuard` checks every exposed row.

Current-candle future high/low is not used to generate a decision. By default, a fixture signal
at T can execute no earlier than the following candle. Execution simulation begins only after an
order exists.

Uploaded indicators are disabled because unknown calculations may leak future values. OHLC cannot
reveal target/SL event order; same-candle ambiguity is reported and conservatively resolved by
default. Critical future access blocks the run and is represented by a violation contract.

