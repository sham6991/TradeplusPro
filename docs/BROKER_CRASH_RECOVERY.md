# Broker Crash Recovery

Startup recovery inspects pending orders, active trades, and filled quantity without sufficient
protection. Pending or active state blocks new entries until reconciled. Unprotected quantity
requires immediate user review and triggers the kill switch.

Phase 9 reports required actions but does not send an emergency real order. Unknown state must be
resolved through fresh broker snapshots and explicit reconciliation.
