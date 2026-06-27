# Broker Trade State Machine

The protected flow is ENTRY_PENDING → ENTRY_PARTIALLY_FILLED/ENTRY_FILLED → SL_PENDING →
TRADE_PROTECTED → TRADE_ACTIVE → EXIT_PENDING → TRADE_CLOSED.

`ENTRY_FILLED → TRADE_ACTIVE` is explicitly forbidden. Each confirmed partial fill increases the
quantity requiring protection. A missing/rejected SL enters PROTECTION_FAILED, then
RECONCILIATION_REQUIRED or ERROR_LOCKED. Manual/broker mismatches also require reconciliation.
