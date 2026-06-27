# UI Testing

Phase 11 UI tests are backend-driven because the frontend is a static dependency-free SPA.

## Covered by `tests/test_phase11_ui_control_room.py`

- `UiStateService` registration in `ServiceContainer`.
- `/api/ui/*` endpoint availability and snapshot shape.
- dashboard module card coverage.
- real-mode readiness remains locked.
- broker real entry returns `real_order_sent=false`.
- SPA routes serve `frontend/index.html`.
- `/api/status`, `/health`, and `/kite/callback` remain available.
- UI snapshots do not expose sample secrets.
- frontend source has no direct Kite SDK/API or real-order browser logic.
- polling configuration is bounded.

## Manual smoke

Run:

```powershell
.\scripts\run_dev.ps1
```

Then open:

- <http://127.0.0.1:8000/>
- <http://127.0.0.1:8000/dashboard>
- <http://127.0.0.1:8000/safety>
- <http://127.0.0.1:8000/api/ui/app-shell>
- <http://127.0.0.1:8000/api/ui/dashboard>
