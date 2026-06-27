# Phase 12 Real Mode Checklist

The final readiness report is produced by `RealModeService.run_readiness()`.

Required checks:

- Phase 12 backend active.
- Single backend server.
- Frontend has no trading decision logic.
- Exact phrase accepted: `I ACCEPT REAL MONEY RISK`.
- Selected lots equal one.
- Selected CE and PE contracts are present.
- Zerodha session valid or mocked test gate enabled.
- Instrument master fresh or mocked test gate enabled.
- Lot size and tick size present.
- Live Zerodha data source for real use; fake/replay cannot unlock real mode.
- Module 1 ready.
- Module 2 ready with valid thesis and protective SL plan.
- Same-contract dry-run entry/SL/exit passed.
- Funds/margin check passed.
- Broker reconciliation clear.
- Manual intervention clear.
- Kill switch clear.
- Final arming accepted.

Default startup status is locked because there is no active unlock session, no accepted risk
confirmation, no passed readiness report, and no real reconciliation.
