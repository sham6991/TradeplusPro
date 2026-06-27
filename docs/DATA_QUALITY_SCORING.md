# Data Quality Scoring

Scores range from 0 to 100:

- EXCELLENT: 90–100
- GOOD: 75–89
- USABLE_WITH_WARNINGS: 60–74
- WEAK: 40–59
- UNSAFE: below 40

Scoring starts at 100. Current deterministic penalties include missing required fields (-50 each),
timestamp parse errors (-40 each), future historical timestamps (immediate 100-point penalty),
invalid OHLC, duplicates, missing derivative volume, missing option bid/ask, low-confidence
mapping, timezone assumptions, unknown file type, and unmapped columns.

A clean, exact-mapped OHLC sample scores EXCELLENT. A sample with duplicate timestamps, missing
execution context, ambiguous mappings, and assumptions falls to WEAK/UNSAFE. The score never
overrides critical errors: required-field, timestamp, and future-data failures block use even if
other rows are clean.

Phase 2 can permit only canonical backtest-data preparation when a candle sample is valid and
scores at least 60. Paper and real execution remain locked regardless of score.
