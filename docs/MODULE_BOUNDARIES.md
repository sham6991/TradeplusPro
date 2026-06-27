# Module Boundaries

All services are app-owned singletons in `ServiceContainer`. API routes depend on the
container and do not instantiate modules directly.

## Module 1 — Market Behaviour Analysis Engine

Phase 7 reads canonical live/replay/historical context and outputs explainable market permission.
It owns regime, bias, playbooks, confidence caps, and market safety filters. It is forbidden from
orders, final entries, SL/targets, sizing, random strikes, raw clients, or account mutation.

## Module 2 — Trade Entry / Exit Strategy Engine

Allowed later: build thesis, readiness, urgency, SL/target, and exit plans from governed inputs.
Forbidden: broker calls, independent raw-direction decisions, or strike scans. Phase 1 returns
`NOT_READY`, `WAIT`, and `NO_TRADE`.

## Module 3 — Zerodha Broker Order Execution Engine

Allowed only in later phases: validated placement/modification/cancellation and reconciliation.
Forbidden in Phase 1: connection, order actions, or fake success. The service exposes locked state;
`reject_order_attempt()` returns `success=false` and `PHASE_1_LOCKED`. No order route exists.

## Module 4 — Institutional Market Data Handling Engine

Allowed later: WebSocket lifecycle, latest ticks, candles, freshness, and quality. Forbidden in
Phase 1: network calls, subscriptions, quotes, or trading logic. Status is `UNAVAILABLE`, quality
is zero, and new entries are blocked.

## Module 5 — Institutional Paper Trading Broker Simulator

Allowed later: broker-like simulation, fills, ledger, and charges. Forbidden in Phase 1: invented
orders or fills. Paper mode is unavailable and no active paper trade exists.

## Module 6 — Backtesting + Canonical Data Schema Engine

Phase 2 implements the canonical schema registry, aliases, conservative file detection, mapping,
normalization, validation, quality scoring, and safety gates. It may prepare validated candle data
but cannot simulate trades, fills, SL/targets, P&L, or full backtests.

## Module 7 — Zerodha Connection, Session & Single Local Server Engine

Phase 3 implements one broker connection manager, session/callback flow, encrypted credential
vault, client factory, instrument master, and permission matrix. Module 7 alone may import the
official SDK and construct clients. It may validate profile and fetch instruments. It may not
connect/subscribe WebSockets or call orders, margins, positions, or orderbook APIs.

## Module 8 — UI/UX Control Room

Phase 1 provides a backend `UiStateSnapshot` only. The UI displays backend state and never decides
or executes trades. The Phase 0 static page remains; no framework UI was introduced.

## Module 9 — Settings and User Input Governance

Owns the read-only settings registry and safe defaults. Dangerous values cannot be enabled through
environment variables or API routes. No second settings source is allowed.

## Phase 4 Module 4 implementation

Market Data owns subscription intent, normalization, latest ticks, bounded analytical queues,
candles, freshness, quality, latency, backlog, reconnect/gaps, and replay. Module 7 alone owns raw
WebSocket credentials/client construction and parsing. Module 4 cannot create a client, read
tokens, place orders, or calculate strategy.

## Phase 5 Module 5 implementation

Paper Broker owns the virtual account/session, order/trade state, validation, depth/LTP fills,
partial fills, protective SL, SL-limit miss/recovery, ledger, estimated charges/net P&L, exports,
stress/replay, and readiness. It consumes Module 4 canonical ticks and Module 7 instruments.
It cannot access raw clients, call Zerodha orders/margins, select strikes, decide strategy, or
unlock real mode.

## Phase 6 Module 6 implementation

Backtesting owns canonical historical datasets, alignment, historical clock/no-lookahead,
strategy adapters, historical order/fill simulation, isolated account/P&L, metrics, reliability,
and reports. It may inspect Module 7 historical capability but does not construct clients.
It cannot use live ticks, mutate paper state, invent final Module 1/2 logic, or call broker writes.

## Phase 7 Module 1 implementation

Market Behaviour consumes Module 4/6 canonical contexts, Module 7 instrument/session metadata,
central settings, and audit. It does not own WebSocket/client creation or execution. Module 6 may
call its historical adapter, but Module 6 remains the sole owner of backtest fills/accounts.
# Phase 8 boundary

Module 1 grants WAIT/WATCH/READY/NO_TRADE market permission. Module 2 validates the user-selected
contract and creates a thesis, strategy plan, active-management decision, and unexecuted Module 3
instruction. Module 3 is the only future owner of broker writes. Module 5/6 remain the owners of
paper/backtest simulation and account mutation.
# Phase 9 boundary

Module 1 grants market permission. Module 2 creates the thesis and unexecuted instruction.
Module 3 alone builds and validates broker requests, but Phase 9 limits it to dry-run/fake
adapters. It cannot select a contract, call real order writes, or mutate paper/backtest accounts.
# Phase 10 boundary

Module 9 governs user inputs and settings only. It does not connect to Zerodha, fetch quotes, read
market direction, build trade thesis, simulate fills, run backtests, or place/modify/cancel broker
orders. It supplies registry metadata, validation, dependency checks, safety guards, mode-aware
filters, setup wizard data, reviews, profiles, import/export/reset, audit events, and UI-ready
settings models.

# Phase 11 boundary

Module 8 owns presentation state only. It composes snapshots from backend services through
`UiStateService`, serves `/api/ui/*`, and renders `frontend/index.html`.

Module 8 cannot call Kite APIs, create SDK clients, subscribe WebSockets, fetch quotes, select
strikes, infer market direction, create trade plans, mutate paper/backtest accounts, or place,
modify, or cancel broker orders. Browser code may only call local backend APIs.

# Phase 12 boundary

`RealModeService` owns controlled real-mode arming, readiness, exact risk confirmation, gate tokens,
incident locks, session state, journal, and export. It may only delegate order-shaped requests to
the controlled real-mode adapter after its backend gates pass.

Module 3 remains the owner of the general broker execution engine. Phase 12 does not enable broad
`real_order_execution_enabled`, does not let Module 1/2 place orders, and does not put trading logic
in the frontend. MARKET, SL-M, MIS, CO/BO, random contracts, persistent unlock, and more than one
lot remain out of bounds.
# Phase 14 final boundary freeze

The frontend remains display/control only and cannot decide trades or call Kite directly. Module 1
produces market permission, Module 2 produces strategy plans, Module 3 owns dry-run/fake execution,
`RealModeService` gates controlled real actions, and `LiveOpsService` gates production readiness.
No module may bypass protective SL, dry-run, reconciliation, kill switch, live ops, daily
confirmation, or selected-contract checks.
