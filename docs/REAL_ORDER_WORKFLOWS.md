# Phase 12 Real Order Workflows

Every real-mode action requires a fresh `RealGateToken`. Tokens are action-specific, session-bound,
 contract-bound, quantity-bound, price-bound, short-lived, and consumed after one use.

## Entry

1. User accepts exact risk phrase through backend API.
2. Final readiness passes.
3. Real mode is armed for the current process/session.
4. Backend creates an `ENTRY` gate token for the selected contract.
5. Entry request is accepted only as `BUY LIMIT`, `NRML`, `regular`, `NFO`, one lot.
6. The mocked controlled adapter returns broker acknowledgement only. The app does not assume fill.

## Protection

1. A pending/fill context must exist.
2. Backend creates a `PROTECTIVE_SL` token.
3. Protective stop is accepted only as `SELL SL`.
4. Trade becomes active only after protective SL acknowledgement.

## Exit

Exits require protected active-trade context and are accepted only as `SELL LIMIT`.

## Emergency exit

Emergency exits still require real position context and are accepted only as aggressive `SELL LIMIT`.
MARKET and SL-M remain blocked.
