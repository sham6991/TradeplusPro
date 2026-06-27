# Final Release Candidate

Version: `0.14.0-rc1`

Phase 14 completed final QA, UI polish, scripts, docs, acceptance tests, security review,
performance review, and release-candidate metadata.

## Final app state

- Single FastAPI backend: `backend.main:app`.
- Static local Control Room UI.
- Central settings governance.
- Paper, backtest, dry-run, real-mode review, live ops, reports, and audit surfaces.
- Controlled 1-lot real mode only.

## Release checklist

```powershell
cd C:\Users\ravku\Documents\PythonFiles\TradeplusPro
.\scripts\doctor.ps1
.\scripts\run_tests.ps1
.\scripts\run_dev.ps1
```

In another PowerShell window:

```powershell
.\scripts\check_phase13_live_ops.ps1
.\scripts\final_release_check.ps1
```

## Known limitations

- Static frontend; no npm build pipeline is present.
- Settings persistence is in-memory.
- Live broker production usage remains behind controlled gates and operator responsibility.
