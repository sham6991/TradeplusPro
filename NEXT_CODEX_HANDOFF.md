# Next Codex Handoff

## Current state

Phase 14 is the final release candidate (`0.14.0-rc1`) on top of Phase 13 live-operations
hardening and Phase 12 controlled one-lot real-mode safety unlock. The backend has
`RealModeService`, `LiveOpsService`, `/api/real-mode/*`, `/api/live-ops/*`, UI readiness surfaces,
release scripts, final docs, and a static dependency-free SPA served by `backend.main:app`.

The UI displays backend state only. It does not fetch quotes, run backtests, manage trades, connect
directly to Zerodha, or move strategy logic into the browser.

## Safety boundary

- Real Zerodha order placement, modification, and cancellation remain locked by default.
- Real-mode profiles/reviews do not enable `real_order_execution_enabled`.
- Phase 12 controlled unlock is runtime-only: exact risk phrase, final readiness, session-scoped
  arming, clear reconciliation, clear kill switch, no incident, and fresh per-action gate tokens.
- Phase 13 production readiness is also required before arming real mode.
- Only one-lot selected-contract BUY LIMIT entry, SELL SL protection, and SELL LIMIT exit/emergency
  exit can pass the Phase 12 gate.
- MARKET, SL-M, MIS, CO, BO, random strikes, >1 lot, frontend trading logic, and persistent unlock
  remain blocked.
- Dangerous settings are hidden by default and require `CONFIRM_DANGEROUS_SETTING`.
- Secrets remain masked and excluded from export by default.
- UI action metadata marks real-order actions locked; the frontend has no real-order endpoint call.

## Commands

```powershell
cd C:\Users\ravku\Documents\PythonFiles\TradeplusPro
.\scripts\doctor.ps1
.\scripts\run_tests.ps1
.\scripts\run_dev.ps1
.\scripts\check_phase13_live_ops.ps1
.\scripts\final_release_check.ps1
```

Inspect `/`, `/dashboard`, `/safety`, `/api/ui/app-shell`, `/api/ui/dashboard`,
`/api/ui/alerts`, `/api/ui/safety-checklist`, `/api/ui/real-mode-readiness`,
`/api/real-mode/status`, `/api/real-mode/readiness`, `/api/live-ops/status`,
`/api/live-ops/production-readiness`, `/api/live-ops/broker-latency`,
`/api/live-ops/rate-limits`, `/api/live-ops/websocket-health`,
`/api/live-ops/order-update-health`,
`/api/settings/registry`, `/api/settings`, `/api/settings/mode/PAPER`,
`/api/settings/review/PAPER`, `/api/settings/wizard/status`, `/api/settings/profiles`, and
`/api/settings/audit`.

## Recommended next work

No Phase 15 is planned. Future maintenance should keep the safety envelope intact: durable
unlock/live-ops audit persistence, deeper browser tests, richer report drilldowns, and live broker
adapter wiring behind the same Phase 12/13/14 gates. Do not broaden real trading beyond the
controlled one-lot policy without a fresh Kite documentation review and explicit new instruction.
