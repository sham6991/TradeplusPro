# Settings Setup Wizard

The setup wizard is backend-only in Phase 10 and returns UI-ready step models.

Backtest steps cover schema, dataset, and assumptions. Paper steps cover paper balance, contracts,
lots, and fill model. Dry-run steps cover contracts, broker order policy, and execution checklist.
Real-mode steps cover connection/risk review and a blocked lock-confirmation step.

Blocked steps return exact reasons, such as real execution being phase-locked or kill switch state
being unresolved.
