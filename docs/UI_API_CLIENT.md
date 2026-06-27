# UI API Client

The Phase 11 frontend uses a small local API client in `frontend/index.html`.

## Rules

- Calls are relative to the local FastAPI app.
- No direct Kite or browser SDK calls are allowed.
- Responses are recursively redacted before rendering when values are displayed generically.
- Polling is bounded and pauses low-priority refresh when the document is hidden.
- Snapshot polling is not a market-data feed and must not replace WebSocket processing.

## Primary UI endpoints

- `GET /api/ui/app-shell`
- `GET /api/ui/dashboard`
- `GET /api/ui/alerts`
- `GET /api/ui/navigation`
- `GET /api/ui/top-status`
- `GET /api/ui/bottom-status`
- `GET /api/ui/right-panel`
- `GET /api/ui/safety-checklist`
- `GET /api/ui/real-mode-readiness`
- `GET /api/ui/reports`
- `GET /api/ui/frontend-config`
- `GET /api/ui/actions`

The UI also reads existing safe APIs such as `/api/settings`, `/api/settings/audit`,
`/api/connection/status`, `/api/market-data/status`, `/api/trade-strategy/decision`, and
`/api/broker-execution/status`.
