# Backtest Data Alignment

Execution datasets are explicitly selected CE or PE contracts. Their decision timestamp must
exist exactly; option execution prices are never forward-filled. Missing execution candles skip
the setup and create invalid-sample evidence.

Context datasets such as Nifty futures, spot, and Bank Nifty may use only an exact or nearest
earlier candle when enabled. A future context row is never selected. The alignment report counts
missing execution/context candles, previous-context use, skipped points, time ranges, and an
alignment score.

