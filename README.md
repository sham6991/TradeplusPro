# Tradeplus Pro

Tradeplus Pro is a Windows-first local Nifty options application built under strict safety gates.

Phase 14 is the final release candidate (`0.14.0-rc1`) on top of the Phase 13 live-operations
hardening and Phase 12 controlled real-mode safety unlock.
The app remains a single FastAPI server with a dependency-free static dashboard, backend-owned
snapshots, searchable/auditable settings, and no browser-side trading logic.

Real trading is still locked by default. Broad Zerodha order placement remains disabled through
`real_trading_enabled=false`, `real_order_execution_enabled=false`, and
`real_order_placement_locked=true`. The only possible real permission is the runtime-computed
`RealModeService.real_order_allowed`, and only for session-scoped, one-lot, selected-contract
BUY LIMIT / SELL SL / SELL LIMIT workflows.
Phase 14 keeps Phase 13 live-ops production readiness mandatory before arming real mode.

## Quick start

```powershell
cd C:\Users\ravku\Documents\PythonFiles\TradeplusPro
.\scripts\setup_windows.ps1
.\scripts\doctor.ps1
.\scripts\run_tests.ps1
.\scripts\run_dev.ps1
```

## Endpoints to inspect

- <http://127.0.0.1:8000/>
- <http://127.0.0.1:8000/dashboard>
- <http://127.0.0.1:8000/safety>
- <http://127.0.0.1:8000/live-ops>
- <http://127.0.0.1:8000/health>
- <http://127.0.0.1:8000/api/status>
- <http://127.0.0.1:8000/api/schema/registry>
- <http://127.0.0.1:8000/api/connection/status>
- <http://127.0.0.1:8000/api/market-data/status>
- <http://127.0.0.1:8000/api/paper/status>
- <http://127.0.0.1:8000/api/backtesting/status>
- <http://127.0.0.1:8000/api/market-behaviour/status>
- <http://127.0.0.1:8000/api/trade-strategy/status>
- <http://127.0.0.1:8000/api/broker-execution/status>
- <http://127.0.0.1:8000/api/broker-execution/mode>
- <http://127.0.0.1:8000/api/settings/registry>
- <http://127.0.0.1:8000/api/settings>
- <http://127.0.0.1:8000/api/settings/mode/PAPER>
- <http://127.0.0.1:8000/api/settings/review/PAPER>
- <http://127.0.0.1:8000/api/settings/wizard/status>
- <http://127.0.0.1:8000/api/settings/profiles>
- <http://127.0.0.1:8000/api/settings/audit>
- <http://127.0.0.1:8000/api/ui/app-shell>
- <http://127.0.0.1:8000/api/ui/dashboard>
- <http://127.0.0.1:8000/api/ui/alerts>
- <http://127.0.0.1:8000/api/ui/safety-checklist>
- <http://127.0.0.1:8000/api/ui/real-mode-readiness>
- <http://127.0.0.1:8000/api/real-mode/status>
- <http://127.0.0.1:8000/api/real-mode/readiness>
- <http://127.0.0.1:8000/api/live-ops/status>
- <http://127.0.0.1:8000/api/live-ops/production-readiness>
- <http://127.0.0.1:8000/api/live-ops/broker-latency>
- <http://127.0.0.1:8000/api/live-ops/rate-limits>
- <http://127.0.0.1:8000/api/live-ops/websocket-health>
- <http://127.0.0.1:8000/api/live-ops/order-update-health>

## Phase 14 release-candidate checks

With the server running, verify live ops and final release state:

```powershell
.\scripts\check_phase13_live_ops.ps1
.\scripts\final_release_check.ps1
```

## Phase 14 safety notes

- UI and settings govern user visibility/input; they do not execute trades.
- Dangerous settings are hidden by default and require `CONFIRM_DANGEROUS_SETTING`.
- Phase-locked dangerous settings remain blocked even with confirmation.
- Secrets such as API secret, access token, request token, enctoken, and checksums are masked and
  excluded from export by default.
- Real Zerodha order execution remains locked unless Phase 12 backend readiness, exact risk
  confirmation, session, reconciliation, kill switch, incident, fresh gate-token checks, and Phase
  13 live-ops production readiness all pass.
- Phase 12 allows only controlled one-lot NFO options workflows: BUY LIMIT entry, SELL SL
  protection, SELL LIMIT exit/emergency exit.
- Phase 13 adds day-start/pre-market checklists, monitor blockers, restart recovery, EOD
  reconciliation, backup/audit integrity checks, chaos drills, and mock live-day simulation.
- Phase 14 adds final QA, UI polish, docs, scripts, and acceptance tests only. It does not add
  trading expansion.
- MARKET, SL-M, MIS, CO, BO, random strikes, more than one lot, and persistent unlock remain blocked.
- The browser does not call Kite APIs or contain real-order placement logic.

The Zerodha callback remains `http://127.0.0.1:8000/kite/callback`.
