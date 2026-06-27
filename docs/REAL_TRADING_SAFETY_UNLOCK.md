# Phase 12 Real Trading Safety Unlock

Phase 12 introduces a session-scoped, backend-only controlled real-mode workflow. It does not turn
on `real_trading_enabled` or `real_order_execution_enabled`; those broad switches remain false. The
only possible positive permission is `RealModeService.get_status().real_order_allowed`, computed at
runtime from readiness, exact user confirmation, reconciliation, kill switch, manual-intervention,
incident, session, and per-action gate-token state.

Allowed real-mode scope:

- One selected NFO options contract from the Phase 12 readiness report.
- One lot only.
- Entry: `BUY LIMIT`.
- Protection: `SELL SL`.
- Exit and emergency exit: `SELL LIMIT`.
- Product: `NRML`.
- Variety: `regular`.

Blocked real-mode scope:

- MARKET, SL-M, MIS, CO, BO, AMO, iceberg, basket, slicing, random strikes, unselected contracts,
  more than one lot, duplicate/second active trades, frontend trading logic, and persistent unlock.

The adapter used by Phase 12 is a mocked controlled adapter for tests and local validation. No test
calls Zerodha order APIs.
