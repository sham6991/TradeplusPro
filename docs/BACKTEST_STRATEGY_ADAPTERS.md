# Backtest Strategy Adapters

`BacktestStrategyAdapter` separates historical infrastructure from strategy logic. Adapters
receive only a time-sliced `HistoricalDecisionContext`.

- `Module1Module2Adapter`: calls existing placeholders and therefore returns NO_TRADE/NOT_READY.
- `FixtureStrategyAdapter`: deterministic development/test input, always labelled TEST_ONLY.
- `DisabledStrategyAdapter`: produces no trade.
- Manual signal files are deferred; their adapter type is reserved.

No final Market Behaviour or Trade Strategy logic is hardcoded in Module 6.

