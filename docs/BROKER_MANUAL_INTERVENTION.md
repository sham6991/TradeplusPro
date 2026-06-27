# Broker Manual Intervention

Manual intervention includes an unknown broker order, broker-side cancellation, quantity/price
change outside the app, or a broker position that differs from local filled-minus-exited
quantity. Detection marks reconciliation as manual intervention and blocks new entries.

Resolution requires inspecting the broker account, updating/restarting from authoritative
snapshots, and obtaining a clean reconciliation. Phase 9 never silently overwrites the mismatch.
