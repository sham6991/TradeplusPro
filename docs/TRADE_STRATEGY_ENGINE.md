# Trade Strategy Engine

Phase 8 implements Module 2. It consumes Module 1 permission plus canonical selected-option,
futures, instrument, freshness, quality, spread, and candle context. It produces a typed thesis,
entry classification, readiness, urgency, mode suitability, quality grade, risk plan, active-trade
management decision, and an unexecuted Module 3 instruction.

Module 1 answers whether CE/PE may be watched or is market-ready. Module 2 independently proves
that the user-selected contract, entry zone, premium response, mode, SL, target, and reward-risk
are usable. Module 3 (Phase 9, not implemented) will own broker preflight and execution.

Module 2 never creates a Kite client, broker order id, fill, paper order, or backtest order. It
does not mutate account state and cannot unlock real trading.
