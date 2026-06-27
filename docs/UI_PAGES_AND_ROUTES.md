# UI Pages and Routes

The FastAPI app serves `frontend/index.html` for these SPA routes:

- `/` and `/dashboard`: Control Room dashboard.
- `/connection`: Zerodha session and credential status.
- `/contracts`: selected contracts only.
- `/market-data`: market data health and freshness.
- `/market-behaviour`: Module 1 permission and reasons.
- `/trade-strategy`: Module 2 thesis/readiness and unexecuted instructions.
- `/execution`: dry-run/fake broker execution with real actions locked.
- `/paper`: paper trading status.
- `/backtesting`: backtest status and reliability.
- `/schema`: canonical schema status.
- `/settings`: Phase 10 settings governance surface.
- `/reports`: local report listing.
- `/logs`: audit/log view.
- `/safety`: safety checklist and real-mode readiness.
- `/help`: safety and architecture help.

`/api/*`, `/health`, and `/kite/callback` are not swallowed by the SPA fallback.
