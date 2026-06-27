# Phase 11 UI Control Room

Phase 11 adds the Institutional UI/UX Control Room on top of the existing single FastAPI backend.
The UI is a dependency-free static SPA served from `frontend/index.html` by `backend.main:app`.

The Control Room is a monitoring and governance surface. It displays backend-owned state for:

- Zerodha connection/session health.
- Selected contracts and canonical data quality.
- Market Behaviour permission and reasons.
- Trade Strategy thesis/readiness and unexecuted Module 3 instructions.
- Broker execution dry-run/fake status.
- Paper trading and backtesting status.
- Settings, profiles, wizard state, audit, reports, and safety.

It does not make trade decisions, select random strikes, fetch Kite data directly, construct Kite
clients, place orders, modify orders, cancel orders, or unlock real trading.

## Runtime shape

- One server: `backend.main:app`.
- One frontend artifact: `frontend/index.html`.
- No `package.json`, dev server, browser SDK, or second backend.
- SPA fallback serves known UI routes while preserving `/api/*`, `/health`, and `/kite/callback`.

## Safety state

Real Zerodha place/modify/cancel remains locked. The UI surfaces the lock through the top bar,
alerts, dashboard, right panel, safety checklist, and real-mode readiness view.
