# Phase 13 Monitoring Rules

## Monitors

- Broker latency: normal, degraded, high risk, unsafe, unknown.
- API rate limits: normal, caution, degraded, high risk, rate-limited, unknown.
- WebSocket health: connected healthy, connected stale, reconnecting, disconnected, unsafe, unknown.
- Order updates: fresh, acceptable, stale, missing, unsafe, unknown.
- System health: healthy, degraded, low disk, write failure, high resource use, unsafe, unknown.
- Clock drift: warning at 2 seconds and blocking at 5 seconds.
- Network: unstable network blocks speed-sensitive entries.
- Heartbeat: missing app heartbeat blocks real arming.

## Important broker-contract reminders

- WebSocket heartbeat is not market data.
- A returned order ID is not a fill.
- Quote keys may be missing; the app must not fabricate depth, timestamps, OI, bid, or ask.
- Snapshot quotes must not become a high-frequency substitute for WebSocket ticks.
