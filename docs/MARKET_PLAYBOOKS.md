# Market Playbooks

Directional playbooks are OR breakout continuation, OR breakdown continuation, CE/PE trend
pullback, and compression expansion. Explicit block playbooks cover chop, traps, event risk, and
unsafe data.

Each playbook carries `ALLOWED`, `WATCH_ONLY`, or `BLOCKED` permission, required and missing
confirmations, invalidation conditions, a confidence base, and a confidence cap. WATCH means the
market thesis is forming. READY requires a recognized allowed playbook, closed-candle structure,
safe data, no blocking filter, and the configured confidence threshold.

