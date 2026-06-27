# Final Troubleshooting

This Phase 14 release-candidate troubleshooting guide favors safe diagnosis over live mutation.

- Zerodha disconnected: open Connection, validate credentials/session, rerun login flow.
- Callback not working: confirm Kite redirect URL is `http://127.0.0.1:8000/kite/callback`.
- Instrument master stale: refresh instruments from Connection.
- Market data not live: confirm Zerodha session, WebSocket state, selected subscriptions, and
  source label.
- WebSocket stale: treat heartbeat as connectivity only; wait for fresh subscribed ticks.
- Order state unknown: stop new entries and reconcile broker orderbook/positions.
- Protective SL missing: lock down and review immediately.
- Reconciliation required: do not arm real mode until clear.
- Manual intervention detected: review broker state and clear intervention.
- Live ops degraded: inspect `/live-ops` blockers.
- UI not loading: check `/health` and browser console, then restart `run_dev.ps1`.
- Tests failing: run `.\scripts\doctor.ps1`, then `.\scripts\run_tests.ps1`.
