# Dangerous Settings Guards

Dangerous settings include real execution, market orders, SL-M orders, MIS/CO/BO orders, multiple
active trades, disabling protective SL, disabling validation/freshness/reconciliation/kill switch,
and exposing secrets to the frontend.

These settings are hidden by default, visible only in expert mode, require
`CONFIRM_DANGEROUS_SETTING`, and are audit logged on every attempt.

Phase-locked settings remain blocked in Phase 10 even with the confirmation phrase. This keeps real
broker order placement, modification, and cancellation impossible.
