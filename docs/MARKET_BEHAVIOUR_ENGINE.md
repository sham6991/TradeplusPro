# Market Behaviour Engine

Module 1 converts canonical market context into permission: `WAIT`, `WATCH_CE`, `WATCH_PE`,
`READY_CE`, `READY_PE`, or `NO_TRADE`. It evaluates session state, opening structure, regime,
bias, playbooks, data quality, and safety filters, then records an explainable decision.

It never selects a contract or calculates an entry, stop, target, quantity, or exit. It cannot
submit paper, backtest, or Zerodha orders. A `READY_*` result only permits Phase 8 Module 2 to
begin its own premium-response, risk, and trade-plan validation.

- `WAIT`: context is usable but directional evidence/playbook is incomplete.
- `WATCH_*`: a side is preferred, but confirmations or confidence are insufficient.
- `READY_*`: market permission is complete; Module 2 confirmation is still mandatory.
- `NO_TRADE`: market, data, event, or safety conditions block participation.

