# Latest Tick Store

`LatestTickStore` keeps one newest canonical tick per instrument token and a symbol index. Older
exchange timestamps cannot overwrite newer state. Reads support token, symbol, role, age, complete
snapshot, stale marking, and clear.

Stored ticks include identity, LTP, quantities, volume, OI, OHLC, bid/ask/depth, spread,
exchange/trade/local timestamps, source mode, freshness, sequence, and quality. The future
execution path must read this store rather than replay every queued analytical tick.
