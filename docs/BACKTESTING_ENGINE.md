# Backtesting Engine

Module 6 runs reproducible historical simulations over canonical candles. It owns dataset
registration, alignment, a historical clock, strategy adapters, simulated orders/fills, a separate
account, charges/net P&L, equity/drawdown, reliability, and reports.

It is not a toy close-price backtester: entry is BUY LIMIT, protection is SELL SL with separate
trigger and limit, exit is SELL LIMIT, missed/partial/ambiguous samples remain visible, and all
assumptions affect reliability.

The engine never calls broker order, margin, position, postback, or WebSocket APIs and never
mutates the paper account. Module 1/2 remains a no-trade placeholder; deterministic fixture
signals are explicitly `FIXTURE_TEST_ONLY`.

