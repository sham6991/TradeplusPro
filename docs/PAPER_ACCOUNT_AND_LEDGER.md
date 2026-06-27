# Paper Account and Ledger

The default virtual balance is ₹100,000. A reset requires explicit confirmation, a positive
balance, no active trade, no pending order, and no error lock. Each reset creates a new immutable
session-settings snapshot and fresh session ledger.

Balance-affecting events are never silent. The ledger records session creation, reset, premium
reservation, fills, protective SL creation, cancellations/rejections, SL trigger/miss/recovery,
charges, net P&L, close, and exports. The current balance is initial balance plus closed net P&L;
available balance subtracts premium reserved for open/pending long-option entries.

An active trade, active SL, unresolved order, or simulator error blocks reset and session close.
