# Testing Strategy

## Phase 0 gates

- Unit tests: central settings and safe defaults.
- API tests: root page and `/health` via FastAPI TestClient.
- Schema validation tests: canonical identity and absent market fields.
- Structure tests: required docs/scripts, one server, ignore rules, no vulnerable Kite SDK, and
  no order code.
- Static checks: Ruff, strict mypy, and Bandit.
- Dependency checks: pip-audit is installed and recorded; run after dependency changes.

## Phase 1 gates

- Contract import and safe-placeholder instantiation across every domain model.
- Locked market behaviour, trade strategy, connection, market data, broker execution, paper, and
  backtest outputs.
- Single app-owned service container and stable service identity.
- `/health`, `/api/status`, `/api/modules/status`, `/api/settings`, and `/api/safety` response tests.
- Registered-route scan proving no real order or Zerodha connection endpoint exists.
- Settings-response scan proving token/secret field names are absent.
- Audit service rejection of sensitive detail keys.
- Configuration validation proving environment overrides cannot unlock dangerous capabilities.

## Phase 2 gates

- Registry version/category/field coverage.
- Exact, ambiguous, fuzzy, duplicate, and indicator mapping behavior.
- Numeric/timestamp normalization with retained unknown columns.
- Missing required fields, invalid OHLC, zero/negative prices, parse errors, future/duplicate/
  unsorted timestamps, and timezone assumptions.
- Index/derivative volume behavior, option bid/ask penalties, and instrument tick/lot blocking.
- Quality bands and schema safety gates.
- All `/api/schema/*` JSON endpoints and continued absence of broker/order routes.

## Later backend tests

- Integration tests for the shared app context and adapters.
- Canonical ingestion and malformed-provider-payload tests.
- Session, subscription, freshness, and order state-machine tests.
- Deterministic backtest and paper broker tests.
- Broker dry-run contract tests with no network or real orders.

## Frontend tests

The Phase 0 static page is covered by the backend smoke test. Once a framework frontend exists,
add component tests, accessibility checks, Playwright E2E smoke tests, no-console-error checks, and
later visual regression coverage.

## Permanent safety tests

- No duplicate server or connection manager.
- No secrets in source, logs, reports, or UI.
- No real-order capability in early phases.
- No raw provider schema in strategy modules.
- No dangerous settings enabled by default.
- No fabricated depth/freshness or quote API scan loops.

## Phase 3 gates

- Fake adapter login, exchange, validation success/failure, logout, and client availability.
- CSRF state rejection and safe missing/error callback handling.
- API/audit/source scans for raw API secret, access token, request token, and authorization data.
- DPAPI encrypted-file roundtrip with plaintext absence.
- Instrument refresh, cache reload, stale detection, missing lookup, and canonical metadata.
- Permission checks proving real and paper live remain false after a valid session.
- Architecture scan proving REST-adapter isolation, one app, and no place/modify/cancel methods.

## Phase 4 gates

- Kite LTP/full/depth/heartbeat parser tests.
- Explicit role/mode subscription and reconnect-pending tests.
- Newest-tick overwrite protection and bounded queue overflow tests.
- Futures/options volume-delta and index-volume-not-applicable candle tests.
- Market-session freshness and quality degradation tests.
- Replay/API/data-health tests with no credentials or market-hours dependency.
- Permanent no-order, no-strategy, one-server, and no-raw-client-in-Module-4 scans.

## Phase 5 gates

- Reset/session/ledger reconstruction and active-state reset blocks.
- Instrument token/symbol, CE/PE, expiry, lot, tick, affordability, freshness, and SL checks.
- Ask-side BUY, bid-side SELL, weighted depth, partial fill, and low-confidence LTP fallback.
- Protective SL quantity, trigger, limit fill, moved-through miss, and recovery state.
- Charges/net P&L, readiness penalties, stress isolation, and CSV/Excel/JSON exports.
- PAPER-only APIs and regression proof that real execution remains locked.

## Phase 6 gates

- Canonical dataset/type/OHLC validation and explicit CE/PE execution selection.
- Exact execution and previous-only context alignment with missing-row evidence.
- Historical clock and future-access blocking.
- TEST_ONLY fixture labelling and Module 1/2 no-trade placeholder behavior.
- BUY LIMIT, SELL LIMIT, SELL SL, adverse-first ambiguity, gap-through miss, and partial fill.
- Isolated affordability/account, estimated charges/net P&L, equity/drawdown, metrics/reliability.
- CSV/Excel/JSON exports and API result views.
- No paper mutation, no broker-write methods, one app/server, and real mode locked.

## Phase 7 gates

- Session, gap, opening-range, structure, regime, bias, playbook, confidence, and reasoning tests.
- Data/freshness/candle-quality, event, expiry, breadth, sector, trap, and no-chase safety tests.
- Bias lock/invalidation and WATCH/READY decay tests.
- Live/replay/backtest source marking and defensive no-future historical filtering.
- Permission-only API tests plus regression checks for paper, backtest, market-data, connection,
  schema, one server, and locked real execution.
# Phase 8 strategy tests

Phase 8 tests use deterministic canonical candles/ticks and no credentials/network. They prove
permission/side/thesis/contract/data/spread/zone/SL/R:R gates, entry classification and urgency,
unexecuted instructions, time/premium/exit priority, do-not-tighten behavior, MFE/MAE,
expiry/spread/re-entry/risk state, API safety, no future data, and continued availability of
Phase 1–7 APIs.
# Phase 9 execution testing

Phase 9 tests are credential-free and market-hours independent. They exercise dry-run/fake
adapters, unsafe order policy, contract/lot/tick/price validation, idempotency, partial fill and
protection state, mutation limits, reconciliation/intervention/recovery, kill switch, API locks,
and legacy route availability. Real adapter results are asserted locked with
`real_order_sent=false`.
# Phase 10 settings governance testing

Phase 10 tests verify registry metadata, duplicate detection, secret masking, dangerous setting
confirmation, phase locks, validation rules, runtime dependency blockers, mode filtering, mode
switching, wizard data, profiles, search, review screens, import/export, reset, audit logging,
settings API routes, and regression safety for broker/trading modules.

# Phase 11 UI Control Room testing

Phase 11 tests verify `UiStateService` registration, `/api/ui/*` contracts, dashboard module cards,
alert and safety locks, real-mode readiness, static SPA routing, preservation of `/api`, `/health`,
and `/kite/callback`, bounded polling config, no sample-secret exposure, and no direct Kite or
real-order browser logic.

# Phase 12 controlled real-mode testing

Phase 12 tests verify default lock state, exact risk confirmation, final readiness, session-scoped
unlock, restart invalidation, fresh/consumed/expired gate tokens, one-lot policy, selected-contract
policy, BUY LIMIT entry, SELL SL protection, SELL LIMIT exit/emergency exit, MARKET/SL-M/MIS/CO/BO
blocks, acknowledgement-vs-fill separation, protective SL activation, guarded modify/cancel,
reconciliation incident lock, secret-free export, API routes, and UI readiness reflection.

All Phase 12 tests use the mocked controlled adapter. They do not call Zerodha order APIs.
# Phase 14 final acceptance testing

Phase 14 adds release-candidate tests for:

- Current phase and release version.
- Single backend entrypoint.
- Core API smoke checks.
- UI polish/no raw icon-key navigation.
- Secret masking in UI/API.
- Source-labelled market-data badge.
- Disconnected Zerodha not showing LIVE ready.
- Controlled 1-lot real mode only.
- Dangerous order types and real expansion blocked.
- Phase 13 live-ops endpoints and scripts.
- Final docs and release marker presence.
