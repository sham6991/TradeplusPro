# Backtest Fill Assumptions

Fill models are conservative, realistic, and optimistic. Optimistic fills are locked off by
default. OHLC touches do not imply a perfect intrabar path.

When target and SL occur in one candle, `CONSERVATIVE_ADVERSE_FIRST` selects the SL for a long
option. Favorable-first resolution requires a dangerous setting and lowers reliability.

A SELL SL triggers when low reaches the trigger. A gap below the sell limit without recovery is
an SL-limit miss; the current Phase 6 simulator records the miss and uses an explicit historical
emergency-close assumption. Tick/depth replay sources are represented but live tick access is
never used.

