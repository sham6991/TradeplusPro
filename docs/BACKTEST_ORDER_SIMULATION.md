# Backtest Order Simulation

The simulator uses NFO/regular/NRML-shaped historical orders:

- Entry: BUY LIMIT; OHLC requires `low <= limit`, or historical ask must satisfy the limit.
- Protection: SELL SL; trigger and limit are separate states.
- Exit: SELL LIMIT; OHLC requires `high >= limit`, or historical bid must satisfy the limit.

Lot and tick metadata come from the dataset. Configured fallback values are explicit assumptions.
Historical depth can cap fills; protective SL quantity equals actual filled quantity. Misses,
rejections, cancellations, and partial fills remain reportable.

