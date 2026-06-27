# Phase 13 Live Operations Runbooks

Phase 13 adds a monitoring and runbook layer around the existing controlled real-mode gate. It does
not add a broader trading capability.

## Daily sequence

1. Run day-start checklist.
2. Run pre-market checklist.
3. Review `/api/live-ops/production-readiness`.
4. Keep `/api/live-ops/status` open during the live session.
5. Run restart recovery after any app restart.
6. Run EOD reconciliation and report finalization before considering the day closed.

## Fail-closed rules

- Unknown broker position/order state locks real mode.
- Missing protective SL state during an active real trade requires lockdown.
- Stale WebSocket data, heartbeat-only state, or stale order updates block new entries.
- Audit write failure, missing checklist records, missing SL records, and low disk block real arming.
- Real trading expansion remains locked: no MARKET, SL-M, MIS, CO/BO, random strikes, pyramiding,
  averaging, persistent unlock, or frontend order logic.
