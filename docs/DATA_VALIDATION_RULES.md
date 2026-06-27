# Data Validation Rules

## OHLC

Open, high, low, and close must be numeric and greater than zero. High must be at least open,
close, and low. Low must be no greater than open or close. Invalid rows are reported with row,
field, value, rule, severity, and message. Phase 2 does not auto-repair OHLC.

## Timestamps

Timestamps must parse and be timezone-aware. A naive Indian-market timestamp may be explicitly
assumed as `Asia/Kolkata`; the assumption is recorded. Historical future timestamps are critical
errors. Duplicate and descending timestamps are reported. Impossible or unparseable dates block
the dataset.

## Volume and execution context

Missing index volume is `NOT_APPLICABLE`. Missing futures/options volume is a warning and quality
penalty. Missing option bid/ask is a warning and makes data unsuitable for execution simulation.

## Instruments

Instrument master validation requires token, symbol, tick size, lot size, type, segment, and
exchange; derivatives also require expiry. Missing tick/lot metadata blocks paper and real use.

## Required fields

Required fields vary by file type. Missing candle OHLC/timestamp, tick identity/timestamp/LTP, or
other critical identity fields produces a blocking error. Optional-field absence is visible as a
warning where relevant.

No assumption is silent: reports include errors, warnings, assumptions, timestamps, mapping state,
quality score, and mode gates.
