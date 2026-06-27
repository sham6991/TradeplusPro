# Broker Kill Switch

The kill switch blocks order workflows after explicit user trigger or detected unprotected
recovery state. A reset is accepted only when there are no active trades, pending orders, or
unresolved reconciliation blocks.

It is a state gate, not an emergency-order button. Phase 9 does not place, modify, or cancel real
orders when the switch triggers.
