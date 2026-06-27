# Market Context Model

`MarketContextSnapshot` is the only Module 1 input boundary. Live and replay snapshots are built
from Module 4 canonical ticks/candles and health state. Historical snapshots accept only Module 6
`HistoricalDecisionContext` rows whose timestamp is at or before `decision_time`.

The snapshot records source mode, session phase, canonical futures/spot/Bank Nifty/option data,
quality and freshness summaries, previous/current-day levels, VWAP, breadth, sectors, event risk,
expiry, backlog, and warnings. Missing data is left missing: it lowers confidence or blocks
permission; no depth, timestamps, prices, breadth, or sector values are fabricated.

