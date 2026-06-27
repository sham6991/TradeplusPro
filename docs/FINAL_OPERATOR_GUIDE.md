# Final Operator Guide

This is the Phase 14 release-candidate operator guide.

## Start

```powershell
cd C:\Users\ravku\Documents\PythonFiles\TradeplusPro
.\scripts\run_dev.ps1
```

Open `http://127.0.0.1:8000/`.

## Zerodha connection

Use the Connection page to review credential status, generate login URL, validate session, logout,
and refresh the instrument master. Secrets and tokens are hidden.

## Contracts

Select and validate CE/PE contracts through backend-governed readiness. Random strike scanning and
automatic strike selection are not available.

## Paper / backtest / dry-run

Paper mode is virtual. Backtesting is historical. Dry-run validates order workflows without real
broker placement.

## Live ops

Run:

```powershell
.\scripts\check_phase13_live_ops.ps1
```

Review `/live-ops` and `/api/live-ops/production-readiness`.

## Controlled real mode

Real mode can be armed only after risk confirmation, final readiness, broker reconciliation, dry-run,
live data, live-ops readiness, and safety gates pass. Only one-lot BUY LIMIT, broker-held SELL SL,
and SELL LIMIT exit/emergency exit are allowed.

## Disarm / kill switch / incident

Use backend safety APIs and UI safety surfaces. Incidents lock real mode and require operator
review/reconciliation before any future arming.

## Reports

Use the Reports page and live-ops finalize/backup flows. Secrets are excluded.
