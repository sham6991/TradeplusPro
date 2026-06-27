# Data Quality Engine

Each subscribed instrument receives a deterministic 0–100 score. Inputs include connection,
freshness, active subscription state, exchange timestamp, required option depth, gap/candle state,
and backlog. Labels are `GOOD` (85–100), `USABLE_WITH_CAUTION` (70–84), `WEAK` (50–69),
`UNSAFE` (below 50), and `UNAVAILABLE`.

Future entry readiness requires selected-option and Nifty-futures quality of at least 85, a live
connection, and safe queues. Phase 4 reports this state but cannot authorize market behavior,
strategy, paper execution, broker execution, or real trading.
