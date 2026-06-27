# Architecture Decisions

## AD-001 — One local server

`backend/main.py` is the only server entry point. Future APIs and UI resources extend this app;
separate paper, backtest, Zerodha, or replacement servers are prohibited.

## AD-002 — One Zerodha connection manager

Phase 3 will introduce one central `ZerodhaConnectionManager` owned by the shared application
context. Modules will request governed capabilities instead of constructing independent clients
or WebSockets.

## AD-003 — Canonical schema first

Broker packets, quote maps, instrument CSV rows, candles, orders, and settings are normalized at
boundaries. Strategy code never consumes raw provider fields.

## AD-004 — Dry-run before real execution

`DRY_RUN` is enabled by default; `REAL` is locked. Broker intents must be validated, idempotent,
audited, and confirmed before a future real adapter can receive them.

## AD-005 — Paper/backtest before real trading

Canonical backtests and a broker-like paper simulator must produce evidence before real-mode work.

## AD-006 — Windows-first location

The project lives at `C:\Users\ravku\Documents\PythonFiles\TradeplusPro`. Scripts resolve paths
from their own location and do not require administrator rights.

## AD-007 — Dedicated environment

The environment is `.venv` inside the project. Global package installation is not supported.

## AD-008 — Testing toolchain

Backend gates are pytest/coverage, Ruff, mypy, Bandit, pip-audit, and pre-commit. FastAPI/httpx
support the minimal API smoke test. The Phase 0 frontend is static; JavaScript and Playwright
tooling will be introduced only when a framework UI exists.

## AD-009 — Single service container

One `ServiceContainer` is created for the FastAPI app and stored on `app.state`. It owns each
module service once. Routes receive it through dependency injection, preventing route-local
service graphs and making test substitution explicit.

## AD-010 — Contract-first modular backend

Core behavior, domain contracts, placeholder modules, and API routes are separated under
`backend/core`, `backend/contracts`, `backend/modules`, and `backend/api`. Contracts precede
provider adapters and schema engines.

## AD-011 — Placeholder service pattern

Later-phase modules expose typed status and safe placeholder outputs. They perform no network,
market-data, broker, simulation, or trading side effects and never report fake success.

## AD-012 — Real execution remains structurally locked

Phase 1 has no place/modify/cancel/connect route. Configuration validation rejects attempts to
enable real/paper/backtest modes, unsafe order types, safety bypasses, or non-loopback binding.

## AD-013 — Canonical models before the schema engine

Canonical tick, candle, instrument, order, and result models exist so dependencies can target
stable boundaries. Phase 2 now supplies provider-neutral mapping and validation around them;
live provider ingestion remains deferred.

## AD-014 — Versioned schema registry

Every schema artifact uses `tradeplus_canonical_v1`. Field metadata, aliases, validation, and
reports are inspectable and auditable so future versions can coexist without silent reinterpretation.

## AD-015 — Standard-library bounded CSV parsing

Phase 2 uses Python's `csv` module and typed dictionaries for safe previews. Pandas was not added
because JSON sample validation and bounded CSV previews do not require a dataframe dependency.

## AD-016 — No-silent-mapping policy

Low-confidence mappings never auto-apply. Medium confidence, indicators, ambiguous price aliases,
and duplicate targets require confirmation. Unknown columns are retained as raw extras.

## AD-017 — Quality never overrides safety

Quality scoring explains degradation but cannot unlock a dataset with critical required-field,
timestamp, or execution-metadata failures. Paper and real gates remain locked regardless of score.

## AD-018 — One connection owner and documented HTTP adapter

Module 7 owns all Kite clients. The real adapter implements documented v3 login, token, profile,
logout, and instrument HTTP calls with `requests`; fake and no-op adapters exercise the same
manager. The official SDK was rejected because version 5.2.0 pins vulnerable Autobahn 19.11.2.

## AD-019 — Backend-only encrypted secrets

Credentials default to memory-only. Explicit persistence uses Windows DPAPI current-user
encryption. API contracts contain masked values or presence booleans only.

## AD-020 — Ticker construction is not market-data readiness

Phase 3 established ticker capability without connecting. Phase 4 may connect and subscribe only
through Module 7. Neither socket connection nor heartbeat establishes subscription or fresh-data
readiness.

## AD-021 — Latest state before analytics

The callback updates one newest canonical tick before offering bounded analytical work. Queue
overflow drops old non-critical work and cannot make future execution wait behind candle history.

## AD-022 — Module 7 owns the WebSocket wire

Module 7 owns credentials, `websockets 16`, JSON commands, binary parsing, and socket lifecycle.
Module 4 owns subscriptions and data semantics through a high-level client protocol.

## AD-023 — Connection, subscription, freshness, and readiness are separate

A connected socket or heartbeat is not a valid tick. Reconnect marks subscriptions pending and
readiness remains blocked until valid post-resubscription ticks arrive.

## AD-024 — Paper execution is a separate broker boundary

Module 5 accepts broker-shaped intents but owns only virtual IDs, balances, and state. It has no
dependency on a real order gateway, so paper endpoints cannot accidentally become broker routes.

## AD-025 — Depth first, fallback visibly degraded

BUY consumes asks and SELL consumes bids. Missing depth may use configured LTP fallback, but the
fill is labelled low-confidence and penalized for readiness.

## AD-026 — Protection precedes active trade state

An entry fill creates a SELL SL for exactly the filled quantity before the trade is protected.
Triggered SL and filled SL are distinct; a moved-through limit enters recovery.

## AD-027 — Historical time is a capability boundary

Adapters receive immutable histories ending at decision time. Full datasets remain inside the
runner and future rows are never passed through adapter contracts.

## AD-028 — Execution exact, context previous-only

Option execution requires exact timestamps. Context may use an earlier row when configured but
never a future row. Execution forward fill stays locked.

## AD-029 — Backtest, paper, and broker accounts are independent

Backtest runs own local account/equity objects. They depend on neither the paper manager nor any
broker balance/order client.

## AD-030 — Market permission is not a trade plan

Module 1 may classify market context and return WAIT/WATCH/READY/NO_TRADE, but it cannot choose a
contract or create entry, stop, target, sizing, order, or account state. READY only authorizes
Phase 8 Module 2 to perform independent premium-response and risk validation.

## AD-031 — Historical context is filtered again at Module 1

Although Module 6 already enforces no-lookahead, the Market Behaviour adapter defensively removes
any candle after `decision_time`. This preserves the capability boundary if a malformed caller
constructs a historical context directly.
# Phase 8 decisions

- One immutable `TradeStrategyContext` feeds all live/replay/backtest evaluations.
- Explicit Module 1 playbook evidence outranks generic regime fallback for entry classification.
- Readiness is a hard-gate composition; WATCH can never be promoted to READY.
- SL/target/instructions are plans, not orders. No broker id or fill is representable.
- Active management composes premium, opposite premium, time stop, spread, expiry, MFE/MAE,
  adaptive SL, and a deterministic exit hierarchy.
# Phase 9 decisions

- Keep adapters behind `BrokerExecutionService`; no raw Kite client is created in Module 3.
- Model acknowledgement, fill, protection, and activation as distinct states.
- Apply a local modification hard limit of 10, stricter than Kite's documented maximum of 25.
- Use deterministic idempotency keys and explicit reconciliation rather than optimistic state.
- Keep all real order-write actions hard locked until a later explicitly authorized phase.
# Phase 10 decisions

- Keep `backend.main:app` as the only server entrypoint.
- Keep `app.settings.Settings` immutable and safe-by-default; Module 9 maintains a governed
  in-memory overlay for user-facing changes.
- Treat credentials as write-only connection concerns. Settings APIs expose metadata only.
- Require central metadata for every setting and block exact duplicate keys.
- Dangerous settings are hidden by default, require expert confirmation, and can still be
  phase-locked.
- Real-mode profiles and reviews are informational in Phase 10; they do not unlock real execution.

# Phase 11 decisions

- Keep the Control Room inside the existing `backend.main:app`; no second frontend or backend
  server was added.
- Use a dependency-free static SPA because Phase 11 needs an integrated local dashboard, not a
  separate build pipeline.
- Introduce backend UI snapshot contracts so the browser renders state instead of deriving trading
  behavior.
- Keep polling bounded and visible; snapshot polling is not a market-data feed.
- Keep `/api/*`, `/health`, and `/kite/callback` outside the SPA fallback.
- Keep all real broker writes locked and represent real-mode readiness as review-only.

# Phase 12 decisions

- Keep broad broker real execution locked through settings and Module 3.
- Introduce `RealModeService` as a separate runtime safety gate for controlled one-lot real mode.
- Make `real_order_allowed` computed from backend state, never from a static settings toggle.
- Require exact risk confirmation, final readiness, clear reconciliation, clear kill switch, no
  incident, no manual intervention, active session, and fresh gate token.
- Use a mocked controlled adapter for local tests so no test sends Zerodha orders.
- Treat entry acknowledgement as acknowledgement only; an active trade requires protective SL
  acknowledgement.
- Keep emergency exit as SELL LIMIT only; MARKET and SL-M remain blocked.
# Phase 14 release-candidate decisions

- `backend.main:app` remains the only backend entrypoint.
- Static frontend remains dependency-free; no npm build is required.
- Release version is `0.14.0-rc1`.
- Phase 14 adds QA, UI polish, scripts, docs, and tests only.
- Controlled 1-lot real mode remains the maximum live capability.
- Phase 13 live-ops production readiness remains mandatory for real arming.
