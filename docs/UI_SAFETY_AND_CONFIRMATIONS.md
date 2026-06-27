# UI Safety and Confirmations

Phase 11 keeps dangerous behavior protected in both backend and UI.

## Required guarantees

- Real trading remains disabled.
- Real broker place/modify/cancel remains locked.
- Real-mode readiness is review-only.
- Settings safety guards and dangerous confirmations remain backend-owned.
- Secret values are never returned to UI snapshots.
- The Kite callback never displays tokens.
- Frontend action metadata marks real-order actions as locked.

## UI checklist

The `/api/ui/safety-checklist` response verifies:

- `real_trading_enabled` is false.
- broker real order execution is locked.
- dry-run validation remains the preview path.
- secrets are masked.

`/api/ui/real-mode-readiness` repeats that real order execution is not allowed.
