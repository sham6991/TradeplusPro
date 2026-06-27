# Candle Builder

The bounded analytical worker builds 1-minute and 3-minute candles. Open/high/low/close use the
first, maximum, minimum, and latest valid tick in the bucket. Futures/options volume is cumulative
day-volume close minus bucket-start volume; latest OI is retained. Index volume is `None` with
`NOT_APPLICABLE` and is never fabricated.

Quality flags include complete, partial, low tick count, stale, invalid, gap, repaired, invalid
exchange timestamp, and local-time fallback. A bucket is marked closed only when a later bucket
arrives. Repaired/gap candles cannot silently become complete.
