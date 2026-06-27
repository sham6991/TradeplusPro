# Phase 12 Protective SL Workflow

Phase 12 deliberately separates broker acknowledgement from fill state.

- Entry acknowledgement does not create an active trade.
- The trade is considered active only after a protective `SELL SL` acknowledgement.
- If protective SL placement fails, `RealModeService.lockdown()` records an incident and disarms the
  session.
- Cancelling a protective SL without a confirmed replacement is blocked.

This preserves the Phase 9 broker safety principle: never treat an order acknowledgement as a
position, never assume a stop exists unless the backend has explicit acknowledgement.
