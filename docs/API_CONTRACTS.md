# API and Domain Contracts

## Phase 2 status

Phase 2 retains the Phase 1 contracts and adds `backend/contracts/schema.py`: versioned field
definitions, file detection, auditable column mappings, normalization reports, validation issues,
timestamp summaries, quality reports, and safety gate results. They do not fetch data, connect to
Zerodha, simulate fills, run backtests, or execute orders.

## Shared enums

`AppMode`, `ModuleStatus`, `TradeSide`, `TradePermission`, `Readiness`, `Urgency`,
`DataQualityStatus`, `SafetyLevel`, and `DangerLevel` live in `backend/core/enums.py`.

## API response envelope

All new `/api/*` routes return `ApiResponse` with `success`, `message`, optional `data`,
`error_code`, `warnings`, `request_id`, and timezone-aware `timestamp`.

## Implemented contracts

- `AuditEvent`: event identity, module, type, severity, safe message/details, user action, and
  explicit sensitive-data flags.
- `MarketBehaviourDecision`: module status, market labels, preferred side, trade permission,
  confidence values, reasons, data quality, and generation time. Placeholder permission is
  `NO_TRADE`, side is `NONE`, and confidence is zero.
- `TradeStrategyDecision`: thesis, side, entry type/readiness/urgency, suitability, quality,
  SL/target placeholders, exit state, reasons, and generation time. Placeholder readiness is
  `NOT_READY`.
- `BrokerExecutionState`: locked broker state, order permission, block reason, trade/order/SL
  presence, modification count, and reasons.
- `BrokerOrderIntent`: model-only intent with role, `exchange:tradingsymbol` parts, order fields,
  source mode, and mandatory dry-run default. No route accepts this contract in Phase 1.
- `CanonicalTick`: nullable normalized tick, OI, OHLC, quantities, best prices, depth, timestamps,
  source, subscription mode, freshness, and quality. Missing provider data remains missing.
- `CanonicalCandle`: basic OHLCV/OI identity, timeframe, source, and quality metadata. Full mapping
  and validation belong to Phase 2.
- `CanonicalInstrument`: provider identifiers, stable exchange/symbol identity, derivative
  attributes, lot/tick sizes, active/expiry state, source, and master date.
- `CanonicalOrder`: normalized IDs, role, instrument, order fields, quantities, state timestamps,
  rejection, modification count, and source mode.
- `CanonicalTradeResult`: comprehensive mode, thesis, entry, risk, exit, P&L, excursion, quality,
  fill model, and remarks fields. It is not a simulator result in Phase 1.
- `ConnectionPermissionMatrix`: Zerodha, session, instrument, WebSocket, historical, paper,
  backtest, dry-run, margin, and real-order permissions. Every external permission is false.
- `SettingsRegistryEntry`: display metadata, current/default value, allowed range, mode scope,
  visibility, danger, confirmation/restart/reconnect controls, dependencies, and audit metadata.
- `AppStateSnapshot` and `UiStateSnapshot`: one backend-owned view of application and module state.

## Provider boundary rules

- Strategy modules never consume raw Zerodha, WebSocket, or CSV fields.
- Persistent quote identity uses `exchange:tradingsymbol`; tokens are provider subscription IDs.
- Missing quote keys, prices, timestamps, OI, and depth are not fabricated.
- Connection, heartbeat, subscription, freshness, and readiness are separate concepts.
- Order intent, submission, OMS acceptance, exchange state, and execution remain separate states.
- Broker order/history state will be authoritative in later phases.

## Phase 2 expansion

Implemented in Phase 2: canonical mapping reports, validation errors, source-column provenance,
quality rules, retained raw extras, and deterministic sample adapters. Full provider adapters and
live ingestion remain deferred.

## Phase 3 connection APIs

`/api/connection` exposes status, write-only credential input, login URL generation, session
validation/logout, the permission matrix, static-IP status, and local instrument status/refresh/
lookup. `/kite/callback` is the only redirect endpoint. All JSON uses `ApiResponse`; callback HTML
contains no token. `CredentialStatus`, `ConnectionStatus`, `TokenExchangeResult`, and
`ConnectionPermissionMatrix` intentionally expose presence flags and masked fields, never raw
secrets.

## Phase 4 market-data APIs

`/api/market-data` exposes explicit subscriptions, source lifecycle, latest canonical ticks,
candles, quality, freshness, latency, backlog, and development replay. `/api/data-health` combines
connection, subscription, tick, candle, and readiness state. All execution readiness remains false.

## Phase 5 paper-broker APIs

`/api/paper` exposes virtual account/session state, ledger, orders, trades, fill checks,
replay/stress, reports, and advisory readiness. Paper contracts are split across
`paper_account.py`, `paper_orders.py`, `paper_reports.py`, and `paper_broker.py`.

Paper submission is distinct from broker submission. It cannot return a Zerodha order ID, call
margin/order APIs, or enable `real_order_allowed`.

## Phase 6 backtesting APIs

`/api/backtesting` registers canonical in-memory datasets, previews timestamp alignment, runs
strategy adapters through a historical clock, and exposes sessions, trades, orders, equity,
evidence, assumptions, reliability, and exports. Fixture runs are marked TEST_ONLY.

Backtest orders are local historical evidence. They are neither paper orders nor Zerodha/OMS
orders, and they cannot mutate either account.

## Phase 7 Market Behaviour APIs

`/api/market-behaviour` exposes status, latest decision, safe current/sample evaluation,
reasoning, canonical context, playbooks, regime, bias, and active filters. `MarketBehaviourDecision`
contains permission and evidence only; it contains no final entry, SL, target, quantity, contract
selection, or order object.
# Phase 8 Trade Strategy

`/api/trade-strategy/*` returns thesis, entry, plan, management, and review contracts through the
existing `ApiResponse` envelope. `Module3Instruction.executed` is always false and
`broker_order_id` is always null. Missing quote/depth/timestamp fields remain missing and block or
degrade readiness.
# Phase 9 broker execution

`/api/broker-execution` uses `BrokerWorkflowRequest`, `BrokerOrderResult`,
`PreOrderSafetyChecklist`, `CanonicalOrder`, `TradeExecutionRecord`, `ReconciliationReport`, and
`KillSwitchState` inside the shared `ApiResponse` envelope. Real action endpoints return locked
results and never contain credentials.
# Phase 10 settings governance

Module 9 exposes `/api/settings/*` through the existing `ApiResponse` envelope. The settings API
returns central registry metadata, mode-aware views, readiness reviews, wizard data, profiles,
search, audit, import/export, reset, and guarded dangerous-change results. It never exposes
`api_secret`, `access_token`, `request_token`, `enctoken`, or checksums.

Dangerous changes require `CONFIRM_DANGEROUS_SETTING`; real execution, market orders, SL-M, MIS,
CO/BO, and safety-bypass toggles remain blocked in Phase 10.

# Phase 11 UI Control Room

`/api/ui/*` exposes backend-owned UI snapshots through the existing `ApiResponse` envelope:
app shell, dashboard, alerts, navigation, top/bottom status bars, right panel, safety checklist,
real-mode readiness, report files, frontend config, and safe action catalog.

The UI contracts live in `backend/contracts/dashboard.py` and `backend/contracts/alerts.py`. They
surface mode badges, module cards, alerts, report metadata, polling config, and safety checklist
state. They do not include credentials, access tokens, request tokens, checksums, or real broker
write permission.

Real-order action metadata is marked locked and cannot be used to send a real order from the
frontend.

# Phase 12 controlled real-mode APIs

`/api/real-mode/*` exposes backend-owned controlled real-mode contracts through the existing
`ApiResponse` envelope. The canonical contracts live in `backend/contracts/real_mode.py`.

Important endpoints:

- `GET /api/real-mode/status`
- `GET /api/real-mode/readiness`
- `POST /api/real-mode/readiness/run`
- `POST /api/real-mode/confirm-risk`
- `POST /api/real-mode/arm`
- `POST /api/real-mode/disarm`
- `POST /api/real-mode/gate-token/{action}`
- `POST /api/real-mode/entry`
- `POST /api/real-mode/protective-sl`
- `POST /api/real-mode/exit`
- `POST /api/real-mode/emergency-exit`
- `POST /api/real-mode/modify`
- `POST /api/real-mode/cancel`
- `POST /api/real-mode/reconcile`
- `POST /api/real-mode/lockdown`
- `POST /api/real-mode/export`

The API does not expose credentials. `real_order_allowed` is computed by `RealModeService`, not by
settings booleans. Requests must use a fresh per-action gate token and remain inside the one-lot,
selected-contract, NFO, NRML, regular-variety, BUY LIMIT / SELL SL / SELL LIMIT policy.
# Phase 14 release-candidate API freeze

All local APIs must use the `ApiResponse` envelope unless explicitly documented otherwise for
`/health`. Final release smoke checks cover:

- `/health`
- `/api/status`
- `/api/settings/registry`
- `/api/settings/wizard/status`
- `/api/connection/status`
- `/api/schema/registry`
- `/api/market-data/status`
- `/api/market-behaviour/status`
- `/api/trade-strategy/status`
- `/api/broker-execution/status`
- `/api/paper/status`
- `/api/backtesting/status`
- `/api/real-mode/status`
- `/api/real-mode/readiness`
- `/api/live-ops/status`
- `/api/live-ops/production-readiness`
- `/api/ui/app-shell`
- `/api/ui/dashboard`
- `/api/ui/real-mode-readiness`

No release-candidate endpoint may expose API secret, access token, request token, enctoken,
checksum, raw authorization header, or credential file content. Blocked actions must expose clear
block reasons rather than silent success.
