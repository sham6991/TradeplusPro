# Backtest API

All routes use `/api/backtesting` and are BACKTEST-only:

- `GET /status`, `/adapters`, `/datasets`, `/runs`
- `POST /datasets/register`, `/alignment/preview`, `/run`
- `GET /runs/{id}` plus `/trades`, `/orders`, `/equity-curve`, `/skipped-setups`,
  `/missed-trades`, `/assumptions`, and `/reliability`
- `POST /runs/{id}/export`

Dataset registration accepts canonical candle records and explicit instrument role/contract
metadata. A fixture run must specify `strategy_adapter: FIXTURE_TEST_ONLY` and explicit signals.
Every result exposes assumptions and reliability. No route sends a paper or real order.

