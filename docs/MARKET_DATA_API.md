# Market Data API

Read endpoints:

- `GET /api/market-data/status`
- `GET /api/market-data/subscriptions`
- `GET /api/market-data/latest-ticks`
- `GET /api/market-data/latest-ticks/{instrument_token}`
- `GET /api/market-data/candles?instrument_token=...&timeframe=1m&limit=100`
- `GET /api/market-data/quality`
- `GET /api/market-data/freshness`
- `GET /api/market-data/latency`
- `GET /api/market-data/backlog`
- `GET /api/data-health`
- `GET /api/data-health/instruments`

Control endpoints explicitly register/unregister/apply subscriptions and start/stop live data.
Registration requires token, symbol, exchange, and role; it never scans strikes.

Development/test replay uses `/api/market-data/replay/start`, `/replay/tick`, and `/replay/stop`.
Every replay tick is marked `FAKE_REPLAY`; replay is forbidden in real mode and cannot trigger a
trade.
