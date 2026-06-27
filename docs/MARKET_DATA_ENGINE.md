# Market Data Engine

Module 4 turns Module 7 WebSocket packets or fake replay packets into observable canonical market
data. It owns explicit subscriptions, tick normalization, latest state, bounded analytical queues,
candles, freshness, quality, latency, backlog, reconnect/gap state, and health APIs.

The critical path timestamps, validates, normalizes, updates `LatestTickStore`, updates small
metrics, offers a bounded queue event, and returns. It performs no REST call, strategy work, UI
rendering, database write, or order action.

The analytical path drains ticks on a daemon worker and builds 1m/3m candles. Future entry/exit
logic must read current state and must never wait behind candle analytics. Data readiness is
observational only: market behavior, strategy, paper execution, broker execution, and real trading
remain locked.
