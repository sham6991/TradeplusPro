# UI Architecture

The Phase 11 UI is deliberately thin. Browser code calls local backend APIs and renders snapshots.
All trading, validation, broker, settings, and data semantics remain in backend modules.

## Backend composition

- `backend/contracts/dashboard.py` defines UI snapshot contracts.
- `backend/contracts/alerts.py` defines UI alert contracts.
- `backend/modules/ui_state/` composes snapshots from existing services:
  - `snapshot_builder.py`: shell, navigation, top/bottom bars, safety checklist.
  - `dashboard_adapter.py`: module cards from backend service statuses.
  - `alert_manager.py`: alert synthesis from connection, market data, broker, and settings state.
  - `report_file_manager.py`: safe report listing under project reports folders.
  - `action_router.py`: safe frontend action metadata.
  - `service.py`: UI state facade registered once in `ServiceContainer`.
- `backend/api/routes/ui_state.py` exposes `/api/ui/*` endpoints.

## Frontend composition

`frontend/index.html` contains the route table, renderer, API client, redaction helper, theme
toggle, bounded polling, and responsive layout. It uses no external CDN or package dependency.

## Ownership boundary

The frontend may render and request backend snapshots. It may not:

- call Kite APIs or import Kite SDKs;
- derive independent buy/sell permission;
- send real broker write requests;
- store or display raw secrets;
- treat heartbeat/connection as fresh market data.
