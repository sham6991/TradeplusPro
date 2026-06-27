# Backtest Metrics and Reports

Metrics include initial/final balance, gross/net P&L, charges, return, wins/losses, win rate,
profit factor, expectancy, drawdown, skipped/missed/invalid samples, partial fills, SL misses,
same-candle ambiguity, charges ratio, alignment, sample validity, and reliability.

Reliability combines data quality, alignment, fill realism, no-lookahead cleanliness, validity,
assumptions, and ambiguity. Status is HIGH, MEDIUM, LOW, or UNRELIABLE. Invalid profitable samples
do not become clean wins.

Exports are stored under `reports/backtesting/YYYY-MM-DD/backtest_id/` as detailed CSV files,
JSON audit/config snapshots, and an Excel workbook with Summary, Metrics, Trades, Orders, Equity
Curve, Drawdown, evidence, Reliability, Settings, and Audit Log sheets.

