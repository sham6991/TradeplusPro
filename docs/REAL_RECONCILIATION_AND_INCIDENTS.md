# Phase 12 Real Reconciliation and Incidents

Real mode requires clean reconciliation before new real entries.

Incident lock triggers:

- Broker/app reconciliation mismatch.
- Protective SL failure.
- Explicit lockdown request.
- Kill switch state from Module 3.
- Manual intervention state from Module 3.

An incident disarms the unlock session and makes `real_order_allowed` false. A new clean readiness
and confirmation path is required after review.
