# Phase 13 Chaos Drills and Mock Live Day

Chaos drills are mock-only and do not call Zerodha or send broker orders.

Supported drills:

- WebSocket disconnect before entry.
- WebSocket disconnect after entry before SL.
- REST timeout during SL.
- Manual SL cancellation.
- Session expiry mid-trade.
- App restart with active trade.

The mock live-day simulator writes a local report with `real_orders_sent=false` and
`expansion_allowed=false`.
