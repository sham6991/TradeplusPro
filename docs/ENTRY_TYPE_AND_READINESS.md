# Entry Type, Readiness, and Urgency

Supported entry types include breakout/breakdown, pullback, retest, VWAP reclaim/rejection,
opening-range, gap, momentum, trend continuation, failed-break reversal, compression, and
range-edge reversal.

Readiness is `NOT_READY`, `WATCH`, `READY`, or `BLOCKED`. Module 1 `WATCH_*` can never become
Module 2 `READY`; `NO_TRADE` and side mismatch block. READY also requires a valid thesis,
contract, zone, mode, grade, premium response, spread, data state, SL, target, reward-risk, and
strategy risk state.

Urgency is `WAIT`, `PATIENT`, `NORMAL`, `FAST`, or rarely `IMMEDIATE`. It changes controlled LIMIT
instruction timing; it never authorizes a market order.
