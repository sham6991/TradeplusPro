# Phase 12 Real Mode Testing Strategy

Phase 12 tests prove the safety envelope rather than real broker connectivity.

Covered by `tests/test_phase12_real_mode.py`:

- Default startup is locked and not controlled by static settings booleans.
- Exact risk phrase and required checkboxes are enforced.
- Readiness blocks until all required gates pass.
- Unlock is session-scoped and restart clears it.
- Fresh gate tokens are required, consumed once, and expire.
- One lot only; random/unselected contracts are blocked.
- BUY LIMIT entry, SELL SL protection, SELL LIMIT exit/emergency exit.
- MARKET, SL-M, MIS, CO/BO, wrong exchange, and over-quantity are blocked.
- Entry acknowledgement is not treated as a fill.
- Protective SL acknowledgement activates the trade.
- Modify/cancel/reconciliation/incident/export paths are guarded.
- API and UI readiness surfaces reflect computed backend permission.

Tests use the mocked controlled adapter only; no test sends real Zerodha order calls.
