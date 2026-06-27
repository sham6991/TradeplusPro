# Backtest Charges and P&L

Gross P&L is `(exit average - entry average) × filled quantity`. The engine reuses the documented
Phase 5 Zerodha-like estimate for brokerage, STT, exchange charges, SEBI charges, GST, and stamp
duty. These rates are estimates, not a broker or tax statement.

Net P&L subtracts charges and is the only value posted to the isolated backtest balance and equity
curve. Gross P&L remains visible so scalping charge impact can be measured.

