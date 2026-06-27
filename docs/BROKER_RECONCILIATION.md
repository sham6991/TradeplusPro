# Broker Reconciliation

Reconciliation compares local orders/trades against broker orderbook, tradebook, positions, and
margin snapshots. It detects missing local-at-broker orders, unknown broker orders, quantity or
price changes, broker-side cancellation, position mismatch, and under-protected filled quantity.

Any mismatch blocks new entries. Broker snapshots are authoritative for current broker state;
the local execution event store supplies traceability because the Kite orderbook is day-scoped.
