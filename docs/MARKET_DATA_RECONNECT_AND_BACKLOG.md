# Market Data Reconnect and Backlog

All critical, candle, UI, audit, and future order-update queues are bounded. Queue saturation
drops the oldest non-critical item while `LatestTickStore` remains current. Backlog states are
normal, mild, serious, critical, and data unsafe; serious/critical states degrade readiness.

Disconnect/reconnect marks subscriptions pending, pauses readiness, reapplies explicit tokens and
modes, and waits for fresh ticks. Market-wide and instrument-specific gaps are reported. Candle
repair is an explicit placeholder and never fabricates data. Future exits must use the latest
critical path and cannot wait for analytical queues.
