# Paper Broker Simulator

Module 5 is a virtual NFO options broker. It owns a user-resettable cash account, session,
orders, fills, trades, ledger, charges, reports, stress scenarios, and readiness scoring.

It is deliberately not toy paper trading: LIMIT orders consume the correct market-depth side,
depth shortages can remain partial, LTP fallback is labelled low-confidence, latency/slippage are
recorded, and a triggered SELL SL can miss its limit.

The module reads only canonical ticks from Module 4 and instrument metadata from Module 7. It has
no Zerodha order, margin, position, or order-book client. Real execution remains locked.
