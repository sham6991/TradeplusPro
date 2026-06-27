# Schema Safety Gates

## Backtest preparation gate

Allows canonical candle preparation only when required OHLC/timestamp fields exist, normalization
succeeds, timestamps are not future/invalid, OHLC is valid, and quality is at least usable.
This gate does not run a backtest or calculate P&L.

## Paper gate

Always locked in Phase 2. Critical schema mismatches, missing instrument identity, tick size, lot
size, derivative expiry, or unsafe execution data are additional explicit block reasons.

## Real gate

Always locked in Phase 2. It also blocks on every critical mismatch and incomplete execution
metadata. A high quality score cannot unlock real trading.

Critical examples include missing close, unparseable/future historical timestamps, missing tick
identity, and normalization failures. Warnings are allowed only when assumptions and required
confirmations are visible in the report.

Each gate returns its name, allowed state, blocked modes, reasons, warnings, and confirmations.
