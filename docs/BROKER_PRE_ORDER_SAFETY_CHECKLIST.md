# Broker Pre-order Safety Checklist

Every attempt checks:

- valid Module 2 decision/instruction and explicit matching CE/PE contract;
- NFO option metadata, expiry, lot size, tick size, price/trigger sanity;
- controlled order/product/variety policy;
- selected-option timestamp, freshness, spread, and real-mode depth;
- margin foundation, duplicate idempotency key, one-active-trade rule;
- broker-session requirement for real mode, kill switch, and Phase 9 real lock.

Dry-run can pass without network depth under its explicit setting. `REAL_ENABLED` always fails.
Each checklist, block, dry-run, rejection, and adapter result is stored as an execution event.
