# Tradeplus Pro Master Specification

## Product purpose

Tradeplus Pro is a Windows-first, single-user, local Nifty options trading web application.
It is being built as an auditable decision and execution system, not as an opaque signal bot.

## Modes and scope

The governed modes are `BACKTEST`, `PAPER`, `DRY_RUN`, and `REAL`. Through Phase 1 only `DRY_RUN`
is enabled. The trading scope is Nifty options with manual CE/PE contract selection, one active
trade at a time, and no random strike scanning. No real orders are permitted until later safety
phases are complete.

## Institutional modules

1. Market Behaviour Analysis Engine
2. Trade Entry / Exit Strategy Engine
3. Zerodha Broker Order Execution Engine
4. Institutional Market Data Handling Engine
5. Institutional Paper Trading Broker Simulator
6. Backtesting + Canonical Data Schema Engine
7. Zerodha Connection, Session & Single Local Server Engine
8. UI/UX Control Room
9. Settings and User Input Governance

## Safety principles

- One application, backend, frontend, shared context, and future Zerodha connection manager.
- Broker state is authoritative; an accepted order is not assumed executed.
- Canonical schemas isolate strategies from raw CSV, REST, and WebSocket field names.
- Typed outputs, reason codes, timestamps, logs, and audit events are mandatory.
- Dry-run, paper, and backtest evidence precede real execution.
- Real mode, unsafe order types, multiple active trades, and safety bypasses default off.
- Missing market data remains missing. Freshness is proven, never inferred from connection state.
- Kill switches, preflight checks, confirmation, idempotency, and protective controls may not be
  weakened to make execution easier.

Phase 1 adds architecture contracts and locked services but still builds no market intelligence,
strike selection, broker session, market feed, simulation, or trading capability.
