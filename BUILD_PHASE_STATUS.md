# Build Phase Status

## Current phase

Phase 14 release candidate - implemented. Validation date: 2026-06-27.

## Completed work

- Preserved the single `backend.main:app` entrypoint.
- Registered one `SettingsService` and one `UiStateService` in `ServiceContainer`.
- Preserved Phase 11 dashboard/alert contracts and `/api/ui/*` snapshot endpoints.
- Added Phase 12 `RealModeService`, real-mode contracts, controlled adapter, execution gate, and
  `/api/real-mode/*` routes.
- Added Phase 13 `LiveOpsService`, live-ops contracts, monitoring/checklist endpoints, restart
  recovery, EOD reconciliation, backup/audit integrity, chaos drills, mock live-day, and production
  readiness scoring.
- Added Phase 14 release-candidate marker `0.14.0-rc1`, final UI polish, final docs, acceptance
  tests, Phase 13 verification script, and final release check script.
- Replaced the placeholder frontend with a static dependency-free Control Room SPA served by the
  same FastAPI app.
- Kept Phase 10 settings governance centralized, searchable, auditable, profile-based, validated,
  and mode-aware.
- Kept Phase 9 broker execution dry-run/fake only; broad real broker write actions remain locked.
- Added runtime-computed controlled one-lot real permission, exact risk confirmation, readiness
  report, session-scoped unlock, fresh gate tokens, incident lock, journal, and export bundle.
- Refreshed Kite Connect contract notes for live operations touching broker/order/market-data
  safety.

## Safety state

- Real trading remains disabled by default.
- Broker real place/modify/cancel remains locked outside Phase 12 `RealModeService`.
- Phase 13 live-ops production readiness is required before real arming.
- Phase 12 permits only one-lot selected-contract BUY LIMIT entry, SELL SL protection, and SELL
  LIMIT exit/emergency exit after all backend gates pass.
- MARKET, SL-M, MIS, CO, BO, AMO, iceberg, basket, duplicate-order, and safety-bypass toggles
  remain blocked.
- Secrets are masked in settings/UI responses and excluded from exports by default.
- The frontend has no direct Kite SDK/API calls and no real-order browser logic.

## Validation

- Phase 14 final acceptance tests are present.
- Run the full project gate with:

```powershell
.\scripts\doctor.ps1
.\scripts\run_tests.ps1
.\scripts\check_phase13_live_ops.ps1
.\scripts\final_release_check.ps1
```

The Phase 13 script verifies live-ops status, production readiness, real expansion false, controlled
1-lot state, no visible secrets, app phase 13/14, module registration, and dashboard visibility.

## Known limitations

- Settings persistence is in-memory.
- The frontend is a dependency-free static SPA; no component test runner or visual-regression
  tooling exists yet.
- Phase 13 restart recovery invalidates any in-memory unlock session; restarting the app still
  requires rerunning readiness.
- The controlled adapter is mocked for tests/local validation; production wiring to a real broker
  adapter remains intentionally gated.
