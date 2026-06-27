# CSV Mapping Guide

Mapping is case-insensitive, trims whitespace, collapses repeated spaces, and safely normalizes
underscores/hyphens. The full dictionary is available at `/api/schema/aliases`.

Examples:

- `Date` -> `timestamp`
- `Open`, `High`, `Low`, `Close` -> canonical OHLC
- `open_interest` -> `oi`
- `symbol` -> `tradingsymbol`
- `MA (20,ema,0)` -> `ema_20`, confirmation required
- `LTP` in candle data -> suggested `close`, confirmation required because LTP is not inherently
  a completed candle close

Confidence levels:

- HIGH: 90–100; safe exact aliases may auto-map.
- MEDIUM: 70–89; suggestion requires confirmation for required fields and indicators.
- LOW: below 70; never auto-applied.

If two raw columns target the same canonical field, neither mapping is silently selected. For
example, `close` and `close_price` produce a duplicate-mapping warning and require confirmation.
Unknown columns are retained under `raw_extra_fields`; they are never silently discarded.

File type detection is conservative. Ambiguous headers produce `UNKNOWN` and require later user
classification.
