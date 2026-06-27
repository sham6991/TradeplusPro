# Zerodha Kite Connect Contract Notes

## Review metadata

- Review date: 2026-06-20
- Scope: Phase 3 connection, credentials, login callback, session, clients, permissions, and
  instrument master foundation
- Production broker integration changed: yes, connection/session and instrument-read paths only
- SDK installed: no. `kiteconnect 5.2.0` was evaluated and removed because it pins vulnerable
  `autobahn 19.11.2` (`PYSEC-2020-25`). Phase 3 uses documented HTTP v3 calls via `requests`.
- Credentials required: no

## Official documentation reviewed

1. Kite Connect v3 Introduction and response structure
2. User login flow, token exchange, signing, and funds/margins
3. Orders: placement, modification, cancellation, order book, history, trades, and statuses
4. Margin calculation: order and basket margin requests/responses
5. Market quotes and instruments
6. WebSocket streaming, modes, binary packets, heartbeat, and order updates
7. Historical candle data
8. Postbacks/WebHooks for behavioral understanding only
9. Exceptions, HTTP errors, and rate limits
10. Official `pykiteconnect` v4 API and `KiteTicker` behavior, for alignment only

Official sources:

- https://kite.trade/docs/connect/v3/
- https://kite.trade/docs/connect/v3/response-structure/
- https://kite.trade/docs/connect/v3/user/
- https://kite.trade/docs/connect/v3/orders/
- https://kite.trade/docs/connect/v3/margins/
- https://kite.trade/docs/connect/v3/market-quotes/
- https://kite.trade/docs/connect/v3/websocket/
- https://kite.trade/docs/connect/v3/historical/
- https://kite.trade/docs/connect/v3/postbacks/
- https://kite.trade/docs/connect/v3/exceptions/
- https://kite.trade/docs/pykiteconnect/v4/

## Confirmed API limits

- WebSocket: at most 3 connections per API key.
- WebSocket: at most 3,000 instrument subscriptions per connection.
- Full quote `/quote`: at most 500 instruments per request.
- OHLC `/quote/ohlc`: at most 1,000 instruments per request.
- LTP `/quote/ltp`: at most 1,000 instruments per request.
- Rate limits: quotes 1 request/second; historical candles 3 requests/second; order
  placement 10 requests/second; other endpoints 10 requests/second.
- Orders: 400 per minute, 5,000 per day per user/API key, and at most 25
  modifications per order.

These are ceilings, not application targets. Future code must use WebSocket data for live
streaming and must not turn quote snapshots into a scan-loop substitute.

## Required request keys

- Authentication token exchange: `api_key`, `request_token`, `checksum`.
- Signed requests: `Authorization: token api_key:access_token` and Kite version 3.
- Regular order intent: `variety`, `exchange`, `tradingsymbol`, `transaction_type`,
  `quantity`, `product`, and `order_type`; price, trigger, validity, and related fields are
  conditional.
- Quote identity: repeated `i=exchange:tradingsymbol`.
- WebSocket connection: `api_key` and `access_token`; subscription messages use action plus
  instrument-token arrays.
- Historical candles: `instrument_token`, `interval`, `from`, and `to`; `continuous` and `oi`
  are explicit options.
- Margin calculations: JSON order arrays containing exchange, tradingsymbol,
  transaction_type, variety, product, order_type, quantity, price, and trigger_price.

## Required response fields and mappings

- Envelope: success uses `status=success` and `data`; failures use `status=error`,
  `message`, and `error_type`, with optional `data`.
- Instrument master: instrument_token, exchange_token, tradingsymbol, name, last_price,
  expiry, strike, tick_size, lot_size, instrument_type, segment, exchange.
- Quote/canonical tick candidates: instrument_token, timestamp, last_trade_time, last_price,
  last_quantity, average_price, volume, buy_quantity, sell_quantity, oi, oi_day_high,
  oi_day_low, OHLC, and five-level buy/sell depth.
- WebSocket full mode: instrument token, LTP, last quantity, average price, volume, total buy
  and sell quantity, OHLC, last-trade timestamp, OI, OI day high/low, exchange timestamp,
  and five bid plus five offer depth entries.
- Depth entry: price, quantity, orders. Missing depth must remain missing; it must not be
  synthesized as zero liquidity.
- Historical candle: timestamp, open, high, low, close, volume, and optional OI when requested.
- Order state: order_id, exchange_order_id, parent_order_id, status, status messages,
  timestamps, exchange, tradingsymbol, instrument_token, order_type, transaction_type,
  validity, product, quantities, price, trigger_price, average_price, variety, tag, and guid.
- Margin state: span, exposure, option_premium, additional, cash, var, pnl, charges, and total.

## Missing-key behavior

- Quote APIs may omit a requested `exchange:tradingsymbol` key when no data exists or a
  contract has expired. Callers must check membership before access.
- Nullable timestamps and order identifiers are legitimate state. Missing timestamps must
  never be interpreted as fresh data.
- Instrument tokens can be reused after derivative expiry. Persistent identity must use
  `exchange:tradingsymbol` plus contract attributes where needed.

## Error behavior

- HTTP 400 indicates bad input, 403 an expired/invalid session, 404 missing resource, 429 rate
  limiting, and 5xx service/OMS/network failures.
- Named exceptions include TokenException, UserException, OrderException, InputException,
  MarginException, HoldingException, NetworkException, DataException, and GeneralException.
- Future retry policy must distinguish transient failures from input, session, and risk errors.
- A returned `order_id` means the OMS accepted registration; it does not prove exchange
  receipt or execution. Broker order/history state remains authoritative.

## WebSocket lifecycle behavior

- `ltp` is 8 bytes, `quote` is 44 bytes without depth, and `full` is 184 bytes with depth.
- Market data is binary; order updates and other messages are text.
- A one-byte heartbeat every few seconds only keeps an idle connection alive. It is not a
  valid tick and cannot advance freshness/readiness.
- Connection success does not mean subscriptions are active or market data is ready.
- Individual developers should consume order updates over WebSocket. No public postback
  endpoint is introduced in Phase 1.

## Historical behavior

Supported intervals are minute, day, 3minute, 5minute, 10minute, 15minute, 30minute, and
60minute. Futures/options instrument tokens change across expiries. Continuous data applies
to supported futures/day-candle use, not arbitrary expired option recovery.

## Current code affected

- `backend/contracts/`: safe connection/session/instrument contracts with no raw token fields.
- `app/settings.py`: connection safety settings; all execution remains disabled.
- `backend/modules/schema/`: provider-neutral aliases, registry, mapping, normalization, validation,
  quality scoring, and safety gates. It performs no network calls.
- `backend/modules/connection/`: central adapter, client factory, session, credential vault,
  permission matrix, static-IP model, and instrument cache.
- `backend/modules/broker_execution/service.py`: rejects every order action without side effects.
- `backend/main.py`: one app with safe connection and callback routes; no order actions.
- `docs/API_CONTRACTS.md`: documents broker-boundary behavior without implementing it.

## Compliance tests

- Settings tests prove real trading and dangerous order types are disabled.
- Import and API smoke tests prove startup requires no broker credentials.
- Structure tests prove no duplicate broker/server entry point exists.
- Contract tests prove canonical identity and optional market-data fields are represented
  without fabricating values.
- Route tests prove there is no place/modify/cancel/connect endpoint.
- Container tests prove all routes use the single app-owned service container.
- Phase 2 tests verify instrument-master fields, historical candle ordering, nullable quote/tick
  fields, OI naming, exchange/symbol identity, and execution blocking when lot/tick metadata is
  absent.

## Phase 2 documentation refresh

On 2026-06-19, the official Market quotes and instruments, WebSocket streaming, Historical candle
data, and Orders sections were rechecked before production schema edits. Confirmed provider facts:

- Instrument CSV columns remain instrument_token, exchange_token, tradingsymbol, name, last_price,
  expiry, strike, tick_size, lot_size, instrument_type, segment, and exchange.
- Exchange plus tradingsymbol is the durable identity; derivative instrument tokens can be reused.
- Quote response keys can be absent and must be checked; absence is not converted to zero.
- Full WebSocket packets contain LTP, quantities, OHLC, OI/day OI extrema, timestamps, and five
  bid plus five offer depth levels; heartbeat is not market data.
- Historical candle rows are ordered timestamp, open, high, low, close, volume, with optional OI.
- Phase 2 canonical fields are normalization targets only; no Kite request or client is added.

## Phase 3 documentation refresh

Official sections rechecked on 2026-06-20 before connection production edits:

- Introduction and response/error envelopes
- User login, token exchange, signing, profile, margins, and logout
- Orders, solely to enforce the absence of broker-write methods/routes
- Margin calculation, solely to keep broker-aware margin validation locked
- Instruments and market quotes
- WebSocket connection construction and limits
- Historical candle data
- Postbacks/order updates for lifecycle understanding only
- Exceptions, HTTP errors, and rate limits
- Official `kiteconnect` Python SDK (`KiteConnect`, `KiteTicker`, session expiry hook,
  `login_url`, `generate_session`, `set_access_token`, `profile`, `instruments`, and token
  invalidation)

Phase 3 contract decisions:

- Login starts at `https://kite.zerodha.com/connect/login?v=3&api_key=...`.
- The registered redirect receives a one-time `request_token` whose lifetime is only a few
  minutes. It is exchanged immediately and never persisted.
- Token exchange signs SHA-256 of `api_key + request_token + api_secret`.
- API secret and access token remain backend-only. The access token normally expires at 6 AM the
  next day unless invalidated earlier.
- Session validation uses profile retrieval; the profile endpoint returns no tokens.
- `TokenException` / HTTP 403 clears local authenticated state and requires a fresh login.
- Official logout invalidates the API access token. Local logout must still clear local session
  state if remote invalidation cannot be completed.
- A single backend REST client per API key is appropriate for this single-user local app.
- Phase 3 creates a non-networking ticker credential handle only and never calls `connect`,
  `subscribe`, `set_mode`, or any streaming method. Phase 4 still needs a safe streaming client.
- Instrument master is a large gzipped CSV generated once daily. Fetch at most once per trading
  day/manual refresh, cache locally, and key records by `exchange:tradingsymbol`; derivative
  instrument tokens may be reused after expiry.
- Instrument columns are instrument_token, exchange_token, tradingsymbol, name, last_price,
  expiry, strike, tick_size, lot_size, instrument_type, segment, and exchange.
- Quote caps remain `/quote` 500, `/quote/ohlc` 1000, `/quote/ltp` 1000. Phase 3 performs no
  quote polling.
- WebSocket limits remain 3 connections per API key and 3,000 subscriptions per connection.
  Phase 3 creates no live connection and subscribes to zero instruments.
- Historical fetch is 3 requests/second; other non-quote endpoints are 10 requests/second.
- Order APIs, margin-order APIs, position/orderbook APIs, and postbacks remain unimplemented.

Phase 3 affected code:

- `backend/modules/connection/`: the sole owner of credentials, adapter/client creation, session
  lifecycle, permissions, static-IP readiness, capabilities, and instrument cache.
- `backend/core/security.py`, `masking.py`, and `filesystem.py`: local secret protection and safe
  persistence.
- `backend/api/routes/connection.py` and `kite.py`: safe connection APIs and callback only.
- `backend/contracts/connection.py` and `instruments.py`: no-token API contracts.

Phase 3 compliance tests:

- Fake adapters cover token exchange/profile/instrument success and failure without network.
- Secret scans prove API secret, access token, request token, checksum, and authorization are
  absent from responses/audit logs.
- Route scans prove no order placement/modification/cancellation endpoint or method exists.
- Client tests prove ticker construction does not connect or subscribe.
- Session-expiry tests prove permissions are revoked and CSV schema preparation remains available.

## Phase 4 documentation refresh

Review date: 2026-06-20.

Official sections rechecked before market-data production edits:

- Kite Connect v3 WebSocket streaming: endpoint, authentication query parameters, request
  messages, modes, binary frames, tradeable/index packets, depth, heartbeat, and text updates.
- Market quotes and instruments: daily instrument CSV, durable identity, quote fields, depth,
  missing-key behavior, and snapshot limits.
- Historical candle data: intervals, request parameters, candle ordering, and optional OI.
- Exceptions and HTTP/session behavior.
- Official Python SDK documentation for callback/reconnect behavior alignment only.
- `websockets 16.0` official sync-client documentation for bounded receive buffering, send/receive,
  close behavior, keepalive, and connection errors.

Confirmed limits and wire contracts:

- At most 3 WebSocket connections per API key.
- At most 3,000 subscribed instrument tokens per connection.
- WebSocket endpoint: `wss://ws.kite.trade?api_key=...&access_token=...`.
- Client actions are JSON: `subscribe`, `unsubscribe`, and `mode`.
- Modes are `ltp` (8-byte packet), `quote` (44-byte tradeable packet), and `full`
  (184-byte tradeable packet with depth).
- Index packets are 28 bytes in quote mode and 32 bytes with exchange timestamp.
- One-byte frames are heartbeat only. They prove neither fresh market data nor subscription
  readiness.
- Binary frames can contain multiple length-prefixed packets. Text frames are order updates,
  errors, and broker messages; Phase 4 does not process orders.
- Tradeable full packets map instrument token, LTP, last quantity, average price, volume, total
  buy/sell quantity, OHLC, last-trade timestamp, OI/day extrema, exchange timestamp, and ten
  depth entries.
- Depth contains five bids followed by five offers; each entry has quantity, price, and orders.
- Index packets contain no traded volume or market depth. The app must not fabricate either.
- Quote snapshots remain capped at 500 full quotes and 1,000 OHLC/LTP keys. Missing requested
  `exchange:tradingsymbol` keys are legitimate and must be checked.

Phase 4 implementation decisions:

- Module 7 remains the only owner of WebSocket credentials and the raw connection client.
- Module 7 will use the maintained, already-installed `websockets 16` sync client with bounded
  internal buffering and a Kite binary parser. The vulnerable `kiteconnect`/Autobahn dependency
  remains absent.
- Module 4 owns subscriptions, normalized ticks, latest-state storage, bounded analytical queues,
  candles, freshness, quality, latency, backlog, reconnect state, and data-health APIs.
- The WebSocket callback fast path performs no REST call, strategy calculation, UI rendering,
  database write, or order action.
- Subscription readiness is not inferred from socket connection or heartbeat. A subscription
  becomes active only after valid ticks arrive.
- Latest state is updated before non-critical queue work. Queue overflow drops/coalesces analytical
  work while retaining the newest canonical tick.
- Real orders, paper execution, market behavior, trade strategy, and broker execution remain
  locked.

Phase 4 affected code:

- `backend/modules/connection/websocket.py` and the connection factory/manager: raw WebSocket
  ownership, binary decoding, connection lifecycle, and safe subscription commands.
- `backend/modules/market_data/`: subscription registry, fast path, stores, candle builder,
  freshness/quality, bounded queues, latency/backlog, reconnect/gaps, replay, and readiness.
- `backend/contracts/market_data.py`, `candles.py`, and `subscriptions.py`.
- `backend/api/routes/market_data.py` and `data_health.py`.

Phase 4 compliance tests prove:

- Binary packet/depth/index parsing follows the documented byte layout.
- Heartbeat never creates a tick or marks data ready.
- No REST/order/strategy call occurs in the tick fast path.
- Queues are bounded and latest state survives overflow.
- Reconnect requires resubscription and fresh ticks.
- Fake replay is clearly non-live and unavailable in real mode.

## Phase 5 documentation refresh

Review date: 2026-06-20.

Official sections rechecked before paper-broker production edits:

- Introduction and response structure.
- User authentication, access-token lifetime, and funds/margins fields.
- Orders: constants, placement, modification, cancellation, order book, order history,
  trades, quantities, statuses, and asynchronous order updates.
- Margin calculation request/response shape.
- Instruments and market quotes, including depth and missing-key behavior.
- WebSocket streaming modes, full packets, heartbeats, and text order updates.
- Historical candles and derivative instrument-token expiry behavior.
- Postbacks/WebHooks for lifecycle understanding only; Phase 5 adds no public postback.
- Exceptions, HTTP errors, and rate limits.
- Official Python SDK documentation for naming and lifecycle alignment only. The app continues
  to avoid the vulnerable legacy Autobahn dependency and makes no SDK order call.

Confirmed limits and contract decisions:

- WebSocket remains limited to 3 connections per API key and 3,000 instruments per connection.
- Snapshot limits remain 500 `/quote`, 1,000 `/quote/ohlc`, and 1,000 `/quote/ltp`
  instruments; quote responses can omit requested keys.
- Rate limits remain 1 quote request/second, 3 historical requests/second, 10 order placements
  per second, 400 orders per minute, 5,000 orders per day, and 25 broker modifications per
  order. The paper simulator uses a stricter application limit of 10 modifications.
- A successful placement returns an `order_id` but does not prove exchange receipt or fill.
- Regular order identity requires exchange and tradingsymbol; quantity, product,
  transaction_type, order_type, variety, and validity are explicit. LIMIT requires `price`;
  SL requires both `price` and `trigger_price`.
- Broker order state includes status, average_price, filled_quantity, pending_quantity,
  cancelled_quantity, status messages, and timestamps. The simulator preserves these concepts
  and never equates OPEN with FILLED.
- Long-option entry parity is NFO/regular/NRML/BUY/LIMIT/DAY. Protective stop parity is
  SELL/SL with a trigger price and an actual sell limit price. Triggering does not guarantee
  execution.
- Margin endpoints expose available cash/live balance and utilised debits, span, exposure, and
  option premium. Phase 5 models only a local virtual cash/premium ledger and never calls the
  broker margin endpoint.

Required response fields mapped by Phase 5:

- Instrument master: `exchange:tradingsymbol`, instrument_token, expiry, strike, tick_size,
  lot_size, instrument_type, segment, and active/expired state.
- Canonical tick: last_price, exchange/local timestamps, freshness/quality, best_bid, best_ask,
  and `depth.buy[]`/`depth.sell[]` entries with price, quantity, and orders.
- Paper order parity: order id, role, status, transaction/order/product/variety/validity fields,
  quantity, price, trigger, average price, filled/pending/cancelled quantities, timestamps,
  rejection details, and tag.

Missing-key and error behavior:

- No requested quote key, no tick, no timestamp, no depth, or no instrument metadata is treated
  as unavailable—not zero and not fresh.
- Full-mode depth is preferred. LTP fallback is explicitly labelled low-confidence and is not a
  high-realism readiness sample.
- Input, margin, holding, token, rate-limit, network, and OMS errors remain distinct concepts.
  Phase 5 stores paper rejections without fabricating broker responses.
- WebSocket connection and one-byte heartbeat do not prove a subscription has fresh usable data.

Phase 5 code affected by this contract:

- `backend/contracts/paper_account.py`, `paper_orders.py`, `paper_reports.py`, and
  `paper_broker.py`.
- `backend/modules/paper_broker/`: virtual account/ledger, validation, depth/LTP fills,
  SL-limit miss/recovery, charges/P&L, readiness, stress/replay, exports, and one facade.
- `backend/api/routes/paper.py` and the single `ServiceContainer`.
- `app/settings.py`: safe Phase 5 simulation settings; real execution remains locked.

Phase 5 compliance tests will prove:

- No paper path invokes broker place/modify/cancel or margin APIs.
- Explicit instrument, lot, tick, expiry, affordability, protective-SL, and freshness checks.
- BUY consumes asks, SELL consumes bids, depth shortages remain partial, and LTP fallback is
  labelled low-confidence.
- SELL SL trigger, limit-open, miss, recovery, and fill states are distinct.
- Ledger balance changes are explicit, charges affect net P&L, and reset cannot erase active
  state.
- API, replay, stress, and exports remain PAPER-only while real execution stays locked.

## Phase 6 documentation refresh

Review date: 2026-06-20.

Official sections rechecked before historical-backtesting production edits:

- Introduction and JSON response/error envelopes.
- Authentication and session behavior, solely for optional historical-data capability.
- Orders and order-state fields, solely to mirror LIMIT/SL concepts in an offline simulator.
- Funds and margin fields, solely to keep the backtest account separate from broker funds.
- Instrument master fields and durable `exchange:tradingsymbol` identity.
- Historical candle endpoint, URI/query parameters, intervals, candle ordering, optional OI,
  continuous futures behavior, and derivative-token expiry behavior.
- WebSocket modes/heartbeat and postbacks for boundary confirmation only; backtesting uses neither.
- Exceptions, HTTP errors, and rate limits.
- Official Python SDK historical-data behavior for naming alignment only.

Confirmed historical contract:

- Endpoint identity is `/instruments/historical/:instrument_token/:interval`.
- Required query range is `from` and `to`; optional flags are `continuous` and `oi`.
- Supported documented intervals are `minute`, `day`, `3minute`, `5minute`, `10minute`,
  `15minute`, `30minute`, and `60minute`.
- Candle rows are ordered `[timestamp, open, high, low, close, volume]`; OI is an additional
  final value only when requested and available.
- Historical API rate limit is 3 requests/second. Phase 6 tests and fixture runs make zero
  network requests.
- Derivative instrument tokens change on expiry. The live instrument master contains live
  contracts only; expired option tokens cannot be reconstructed from today's master.
- `continuous=1` supports day candles for historical NFO/MCX futures chains; it is not an
  expired-options recovery mechanism.
- Instrument metadata remains instrument_token, exchange_token, tradingsymbol, expiry, strike,
  tick_size, lot_size, instrument_type, segment, and exchange. Durable storage identity uses
  `exchange:tradingsymbol`, not token alone.

Phase 6 implementation decisions:

- Uploaded/in-memory canonical candles are the implemented source. `ZERODHA_HISTORICAL` is an
  explicit capability placeholder until a separately reviewed read-only fetch workflow is added.
- Historical backtests never use live WebSocket ticks, heartbeat, broker funds, orders, margins,
  positions, or postbacks.
- Exact execution-instrument timestamps are required. Context may use only an earlier candle when
  configured; future context and execution-price forward fill are forbidden.
- The historical clock exposes only rows whose timestamps are at or before decision time.
- OHLC cannot reveal intrabar event order. Same-candle target/SL ambiguity is explicitly resolved
  conservatively by default and recorded as an assumption.
- BUY LIMIT, SELL LIMIT, and SELL SL simulation mirror documented order fields, but every ID and
  state is local `BACKTEST_*`; no OMS/exchange acceptance is implied.
- Instrument lot/tick fallback is an explicit reported assumption. It never silently converts a
  historical option into a current contract.
- Charges reuse the Phase 5 estimated model and remain marked estimated.

Phase 6 code affected by this contract:

- `backend/contracts/backtesting.py`, `backtest_orders.py`, `backtest_reports.py`, and
  `backtest_metrics.py`.
- `backend/modules/backtesting/`: datasets, alignment, historical clock, no-lookahead guard,
  adapters, OHLC/order simulation, SL-limit handling, account/P&L, metrics, reliability, exports,
  runner, and service facade.
- `backend/api/routes/backtesting.py`, safe Phase 6 settings, and the existing service container.

Phase 6 compliance tests will prove:

- Historical clock/adapters cannot observe future candles.
- Execution timestamps are exact and context alignment never selects a future row.
- Missing execution candles, lookahead attempts, assumptions, misses, skipped setups, and invalid
  samples remain visible.
- Conservative same-candle and SL-limit behavior does not assume favorable sequencing.
- Net P&L, charges, equity, drawdown, metrics, reliability, and reports are deterministic.
- Backtests mutate neither paper state nor broker state and contain no place/modify/cancel call.

## Phase 7 documentation refresh

Review date: 2026-06-20.

Official sections rechecked before Market Behaviour production edits:

- Market quotes and instruments: quote identity, nullable/missing keys, OHLC, quantities, OI,
  timestamps, depth, and snapshot limits.
- WebSocket streaming: connection/subscription limits, modes, binary packet fields, index packet
  differences, depth layout, heartbeat, and text-message separation.
- Historical candles: interval names and timestamp/OHLC/volume/optional-OI ordering for the
  backtest adapter boundary.
- Exceptions and HTTP/rate-limit behavior.
- Authentication, orders, margins, and postbacks only to confirm that Module 1 must not consume
  credentials, broker state, or order APIs.

Confirmed market-data limits and fields:

- WebSocket remains limited to 3 connections per API key and 3,000 subscriptions per connection.
- Modes remain `ltp` (8 bytes), `quote` (44-byte tradeable packet), and `full` (184-byte
  tradeable packet including five bids and five offers).
- A one-byte heartbeat is connectivity keepalive only and is never market structure evidence.
- Full quote snapshots remain capped at 500 keys; OHLC/LTP snapshots remain capped at 1,000.
  Requested `exchange:tradingsymbol` keys may be absent and must be checked.
- Quote fields available for canonical behavior analysis include instrument token, exchange and
  last-trade timestamps, LTP, volume, average price, total buy/sell quantities, OHLC, OI/day OI
  extrema, and depth price/quantity/order counts.
- Index packets do not provide tradeable-instrument volume, OI, last quantity, or depth. Module 1
  must not fabricate these fields for Nifty spot/indices.
- Instrument master remains daily, its last price is not real-time, and durable identity remains
  `exchange:tradingsymbol`; derivative tokens can be reused after expiry.
- Historical candle rows remain timestamp, open, high, low, close, volume, with optional OI.

Phase 7 implementation decisions:

- Market Behaviour consumes only Module 4 canonical ticks/candles and Module 6
  `HistoricalDecisionContext`; it does not instantiate a client or read raw packets/CSV fields.
- Closed candles define structure. Latest ticks can describe proximity but cannot alone confirm
  breakout, breakdown, bias reversal, or READY.
- Missing futures data, stale primary data, critical backlog, market-closed state, and unsafe
  canonical quality are hard blocks.
- Missing breadth/sector/event/expiry context remains explicit and applies warnings/caps rather
  than invented safety or confirmation.
- Replay remains labelled replay and cannot be presented as live.
- Module 1 outputs permission/reasoning only. It creates no order object, contract selection,
  entry, SL, target, position size, paper mutation, backtest mutation, or broker write.

Phase 7 code affected:

- `backend/contracts/market_behaviour.py`, `market_context.py`, `playbooks.py`, and
  `market_reasoning.py`.
- `backend/modules/market_behaviour/`: context adapters, session/gap/opening-range/levels,
  trend/regime/bias, playbooks, confidence/caps, breadth/sector, event/expiry, volatility,
  traps/no-chase, data gate, reasoning, and service composition.
- `backend/api/routes/market_behaviour.py`, safe settings, service container wiring, and the
  Module 6 historical adapter.

Phase 7 compliance tests will prove:

- Missing/stale/unsafe primary data and closed sessions override directional evidence.
- Closed-candle structure, opening range, gaps, key levels, regime, bias, playbooks, caps,
  filters, and explanations are deterministic.
- Historical evaluation sees no future rows and returns source mode `BACKTEST`.
- Replay decisions remain visibly replay.
- Market Behaviour mutates neither paper nor backtest accounts and contains no real/paper/
  backtest order submission or broker method call.

## Phase 8 documentation refresh

Review date: 2026-06-20.

Official sections rechecked before Trade Strategy production edits:

- Introduction plus successful/error response envelopes.
- User authentication/login and funds/margins, to preserve credential and account boundaries.
- Orders, order status, order book/history, and asynchronous updates, to keep Module 2
  instructions distinct from accepted or executed broker orders.
- Margin calculation request/response fields, for future Module 3 validation only.
- Instruments and market quotes, including stable quote identity, nullable fields, depth,
  missing-key behavior, and request limits.
- WebSocket streaming modes, connection/subscription limits, heartbeat, OI, timestamps, and
  five-level market depth.
- Historical candles, intervals, row ordering, and optional OI for the no-lookahead adapter.
- Postbacks/order updates for behavior only; Phase 8 adds no public postback endpoint.
- Exceptions, HTTP errors, and rate limits.
- Official `pykiteconnect` v4 `KiteTicker` callback, subscribe, and mode behavior for alignment
  only. Phase 8 imports neither `KiteConnect` nor `KiteTicker`.

Confirmed API limits:

- WebSocket: 3 connections per API key and 3,000 instrument subscriptions per connection.
- Full `/quote`: 500 `exchange:tradingsymbol` keys per request.
- `/quote/ohlc` and `/quote/ltp`: 1,000 keys per request.
- Quote rate: 1 request/second; historical candle rate: 3 requests/second.
- Order placement: 10 requests/second, 400 orders/minute, and 5,000 orders/day.
- Order modification: at most 25 modifications per broker order.

Required request identity and fields relevant to Phase 8:

- Quote identity is `exchange:tradingsymbol`; requested keys may be omitted.
- Instrument metadata required for a selected option is exchange, tradingsymbol,
  instrument_token when available, expiry, strike, tick_size, lot_size, instrument_type, and
  segment.
- A future regular long-option order intent would require variety, exchange, tradingsymbol,
  transaction_type, quantity, product, order_type, validity, and conditional price/trigger
  fields. Phase 8 only describes an instruction and creates no broker request.
- Historical input identity is instrument_token plus interval, `from`, and `to`; `oi` is
  explicit.

Required response fields and application mapping:

- Selected premium: last_price, last_trade_time, exchange_timestamp, local receipt timestamp,
  average price, volume, OI/day OI extrema, best bid/ask, spread, spread percentage, and
  `depth.buy[]`/`depth.sell[]` entries containing price, quantity, and orders.
- Full WebSocket packet: instrument token, LTP, last quantity, average price, volume, total
  buy/sell quantities, OHLC, last-trade timestamp, OI/day extrema, exchange timestamp, and five
  bids plus five offers.
- Historical rows: timestamp, open, high, low, close, volume, and optional OI.
- Order state remains external to Module 2: order_id, status, status messages, quantities,
  average price, and timestamps are broker/Module 3 facts and are never fabricated here.

Missing-key and error behavior:

- A missing quote key, tick, timestamp, bid/ask, depth side, or instrument field remains
  unavailable. Module 2 does not convert absence into zero liquidity, a fresh tick, or a valid
  entry.
- Instrument tokens may be reused after derivative expiry. Decisions retain
  `exchange:tradingsymbol` and contract attributes as identity.
- HTTP 400/input errors, 403/session errors, 429/rate limits, margin/holding/order errors, and
  transient network/OMS 5xx failures remain distinct. Module 2 has no retry or broker-write path.

WebSocket lifecycle behavior:

- Modes remain `ltp`, `quote`, and `full`; only full contains market depth and OI/timestamps for
  tradeable instruments.
- A one-byte heartbeat is connectivity keepalive only. It is not a quote, does not refresh a
  selected premium, and cannot make entry or exit data ready.
- Socket connection does not prove subscription activation or usable data. Phase 8 consumes only
  Module 4 canonical ticks/candles and their freshness/quality state.

Phase 8 code affected by this contract:

- `backend/contracts/trade_strategy.py` and related strategy/management/review contracts.
- `backend/modules/trade_strategy/`: canonical context adapter, thesis, entry/mode/quality,
  contract/zone validation, SL/target/risk, premium/time/exit management, and review logic.
- `backend/api/routes/trade_strategy.py`, service-container wiring, settings, and the Module 6
  historical adapter.

Phase 8 compliance tests will prove:

- Missing selected-contract data, missing quote fields, stale/unsafe data, dangerous spread, and
  heartbeat-only state cannot produce READY.
- No strategy code calls quote snapshots in loops, creates a Kite client, places/modifies/cancels
  a real order, submits a paper order, or mutates a backtest account.
- Module 3 instructions contain no broker order id and remain explicitly unexecuted.
- Historical evaluation filters every visible candle at decision time and does not observe future
  rows.

## Phase 9 documentation refresh

Review date: 2026-06-20.

Official sections rechecked before Broker Execution production edits:

- Introduction and response envelopes.
- User authentication, profile, funds, margins, and session-expiry behavior.
- Orders: constants, placement, modification, cancellation, orderbook, order history, trades,
  tags, temporary statuses, market protection, and autoslice behavior.
- Margin calculation: order margins, basket margins, and charge fields.
- Portfolio positions for reconciliation.
- Market quotes/instruments and WebSocket order updates.
- Postbacks/order updates for lifecycle understanding only; no public postback is added.
- Exceptions, HTTP errors, and documented rate limits.
- Official `pykiteconnect` v4 methods and `KiteTicker.on_order_update` behavior.

Official sources:

- https://kite.trade/docs/connect/v3/
- https://kite.trade/docs/connect/v3/response-structure/
- https://kite.trade/docs/connect/v3/user/
- https://kite.trade/docs/connect/v3/orders/
- https://kite.trade/docs/connect/v3/margins/
- https://kite.trade/docs/connect/v3/portfolio/
- https://kite.trade/docs/connect/v3/market-quotes/
- https://kite.trade/docs/connect/v3/websocket/
- https://kite.trade/docs/connect/v3/postbacks/
- https://kite.trade/docs/connect/v3/exceptions/
- https://kite.trade/docs/pykiteconnect/v4/

Confirmed limits:

- Order placement: 10 requests/second and 400 orders/minute.
- Daily order limit: 5,000 orders per user/API key across segments and varieties.
- Order modification: at most 25 modifications per order; after that, cancel/re-place is required
  by the broker contract, but Phase 9 applies a stricter local hard limit of 10.
- Other endpoints, including orderbook/tradebook/positions/margins: 10 requests/second.
- Quote API: 1 request/second; historical candles: 3 requests/second.
- WebSocket remains limited to 3 connections per API key and 3,000 subscriptions per connection.

Required request fields and policies:

- Regular order placement path is `/orders/:variety`; Phase 9 permits `regular` only.
- Required intent fields are `exchange`, `tradingsymbol`, `transaction_type`, `quantity`,
  `product`, and `order_type`; LIMIT requires `price`; SL requires both `price` and
  `trigger_price`; validity is explicitly `DAY`.
- Nifty option entry policy is NFO/BUY/LIMIT/NRML/regular/DAY.
- Long-option protection policy is NFO/SELL/SL/NRML/regular/DAY with sell limit below trigger.
- Target, strategy, fast, emergency-foundation, and square-off plans use SELL LIMIT; Phase 9 does
  not permit MARKET or SL-M.
- Order tags are alphanumeric and at most 20 characters.

Required response fields mapped:

- Order: order_id, exchange_order_id, parent_order_id, status, status messages, order/exchange
  timestamps, modified, exchange, tradingsymbol, instrument_token, order_type,
  transaction_type, validity, product, quantity, price, trigger_price, average_price,
  filled_quantity, pending_quantity, cancelled_quantity, tag/tags, meta, and guid.
- Common terminal statuses are COMPLETE, REJECTED, and CANCELLED; OPEN and TRIGGER PENDING are
  live states. Temporary states include PUT ORDER REQ RECEIVED, VALIDATION PENDING,
  OPEN PENDING, MODIFY VALIDATION PENDING, MODIFY PENDING, and CANCEL PENDING.
- Tradebook: trade_id, order_id, exchange_order_id, tradingsymbol, instrument_token, product,
  transaction type, average fill price, quantity, and fill/exchange timestamps.
- Positions: net/day collections with exchange, tradingsymbol, instrument_token, product,
  quantity, overnight quantity, average/last/close prices, value, pnl/m2m, and buy/sell
  quantities/values.
- Margins: span, exposure, option_premium, additional, cash, var, pnl, charges, and total.

Order lifecycle and missing-key behavior:

- Successful placement returns an `order_id` only. It does not prove exchange receipt or
  execution. `exchange_order_id` and exchange timestamps may remain null.
- Entry fill is confirmed only by broker order/trade state and filled quantity.
- Partial fill updates can arrive as `UPDATE`; protection applies only to filled quantity.
- Orders may be modified/cancelled only while open or pending. Unknown broker states block local
  mutation.
- The orderbook/history is transient for the current day. Local event state is required for
  recovery, but broker snapshots remain authoritative during reconciliation.
- Missing broker orders, unknown orders, position mismatches, or manually modified/cancelled
  states are explicit intervention/reconciliation failures.

Error behavior:

- HTTP 400/input, 403/token, 429/rate limit, 5xx network/OMS/service failures, OrderException,
  MarginException, HoldingException, InputException, NetworkException, DataException, and
  GeneralException remain distinct categories.
- Phase 9 stores redacted rejection categories/messages and never exposes credentials or raw
  authorization values.

SDK alignment:

- Official `place_order()` returns the response `order_id`; it does not return a fill.
- `modify_order()` and `cancel_order()` return an order id after request acceptance.
- `orders()`, `order_history()`, `order_trades()`, `trades()`, `positions()`, and
  `order_margins()` are the corresponding read/reconciliation methods.
- `KiteTicker.on_order_update` receives text order-update payloads. Individual developers should
  use WebSocket order updates; Phase 9 adds no public postback endpoint.

Phase 9 affected code:

- `backend/contracts/broker_execution.py`, broker order/state/event/reconciliation/kill-switch
  contracts.
- `backend/modules/broker_execution/`: adapters, order construction and validation, dry-run/fake
  workflows, state machines, protection, duplicate/idempotency, event storage, reconciliation,
  intervention, recovery, and kill switch.
- `backend/api/routes/broker_execution.py`, settings, service-container wiring, and app status.

Phase 9 compliance tests will prove:

- MARKET, SL-M, MIS, CO, BO, unknown contract/lot/tick, stale data, dangerous spread, duplicate
  intent, second active trade, missing Module 2 instruction, and unsafe real gates are blocked.
- Fake acknowledgement/order id remains OPEN until an explicit fill event.
- Partial fills protect only filled quantity and ENTRY_FILLED cannot become TRADE_ACTIVE without
  confirmed protective SL.
- Real adapter place/modify/cancel actions return `REAL_TRADING_LOCKED_PHASE_9`, including with a
  valid fake session.
- No Phase 9 test makes a network call or sends a real broker order.
## Phase 10 documentation alignment — settings governance

Review date: 2026-06-25

Phase 10 adds Module 9, the Institutional Settings, Configuration, and User Input Governance
Engine. This phase does not add broker writes, websocket clients, quote polling loops, or public
postbacks. It centralizes and protects settings that affect those capabilities, so the settings
registry and guards must preserve the Kite Connect contract reviewed below.

### Official Kite Connect sections reviewed

- Kite Connect v3 overview and response structure:
  https://kite.trade/docs/connect/v3/
- Authentication / login, token exchange, profile, funds:
  https://kite.trade/docs/connect/v3/user/
- Orders: https://kite.trade/docs/connect/v3/orders/
- Market quotes and instruments: https://kite.trade/docs/connect/v3/market-quotes/
- WebSocket streaming: https://kite.trade/docs/connect/v3/websocket/
- Historical candle data: https://kite.trade/docs/connect/v3/historical/
- Margin calculation: https://kite.trade/docs/connect/v3/margins/
- Postbacks / WebHooks: https://kite.trade/docs/connect/v3/postbacks/
- Exceptions and errors / API rate limits:
  https://kite.trade/docs/connect/v3/exceptions/
- Python SDK v4 reference: https://kite.trade/docs/pykiteconnect/v4/

### API limits and lifecycle facts confirmed for settings

- Quote snapshot API is limited to 1 request/second; settings must not let snapshot quotes become a
  high-frequency substitute for WebSocket market data.
- Historical candle API is limited to 3 requests/second.
- Order placement is limited to 10 requests/second, 400 orders/minute, and 5000 orders/day.
- Other endpoints are limited to 10 requests/second.
- Order modifications are limited by Zerodha to 25 per order; Tradeplus Pro keeps the safer app
  hard limit at 10 unless a later real-trading phase explicitly re-reviews it.
- A single API key can have up to 3 WebSocket connections.
- A WebSocket connection can subscribe to up to 3000 instruments.
- WebSocket modes are `ltp`, `quote`, and `full`; only `full` includes market depth.
- WebSocket heartbeats are one-byte keepalives and are not valid market data.
- Order placement returning `order_id` is only an acknowledgement, not an execution/fill guarantee.
- Order book/history is daily/transient; settings must preserve reconciliation and manual
  intervention safeguards before real order workflows.

### Request keys and response fields that settings must protect

- Authentication/token exchange uses `api_key`, one-time `request_token`, `checksum`, and returns
  sensitive `access_token`. Settings APIs must never expose `api_secret`, `request_token`,
  `access_token`, `enctoken`, or checksums.
- Order settings must preserve safe use of `exchange`, `tradingsymbol`, `transaction_type`,
  `order_type`, `quantity`, `product`, `validity`, optional `price`, `trigger_price`, and `tag`.
- Tradeplus Pro Phase 10 must keep `MARKET`, `SL-M`, `MIS`, `CO`, `BO`, AMO, iceberg, basket, and
  real order toggles locked off.
- Quote settings must respect `instrument_token`, `timestamp`, `last_trade_time`, `last_price`,
  `volume`, `average_price`, `buy_quantity`, `sell_quantity`, `oi`, `oi_day_high`, `oi_day_low`,
  `ohlc`, and `depth.buy/sell[]` when available.
- Historical settings must preserve `[timestamp, open, high, low, close, volume]` candle semantics
  and treat OI as opt-in (`oi=1`).
- Margin review settings must map `span`, `exposure`, `option_premium`, `additional`, `cash`,
  `var`, `pnl`, `charges`, and `total` without treating missing margin data as approval.

### Missing-key and error behavior

- Quote responses may omit requested instruments; settings must not allow code to fabricate missing
  quotes, depth, timestamps, or OI.
- Kite error responses include HTTP status plus `status`, `message`, and `error_type`; settings
  should preserve safe-mode behavior for `TokenException`, `OrderException`, `InputException`,
  `MarginException`, network/data/general exceptions, and 429 rate limiting.
- Token/session failures must require reconnect rather than proceeding with real-mode review.

### Phase 10 affected code paths

- `backend/modules/settings/*`: central registry, duplicate detection, validation, dependencies,
  mode-aware filtering, safety guard, wizard, profiles, search, import/export, reset, audit, and UI
  adapter contracts.
- `backend/contracts/settings*.py`: public settings models must mask secrets by default.
- `backend/api/routes/settings*.py`: settings APIs must validate and audit every change, hide
  dangerous settings by default, and never expose secrets.
- `backend/core/service_container.py`: routes must use the registered singleton
  `SettingsService`.
- `app/settings.py`: dangerous defaults and real-mode locks remain safe.
- `backend/modules/broker_execution/*`, connection, market-data, paper, backtest, market behaviour,
  and trade strategy services are affected only through governed settings; Phase 10 must not add
  real broker write paths.

### Compliance tests planned for Phase 10

- Registry load, metadata completeness, duplicate detection, semantic duplicate detection, and
  dangerous duplicate rejection.
- Safe and invalid setting update validation.
- Dangerous confirmation and phase-lock rejection for real orders, market orders, SL-M, bypass
  guards, protective SL disabling, and secret exposure.
- Mode-aware settings filter and mode switch blockers for active paper/real/broker/reconciliation
  states.
- Wizard, profile, review, search, import/export, reset, and audit behavior.
- Secret masking/exclusion across every settings API response and export.
- Regression tests proving real trading and broker real execution remain locked and no raw Kite
  order-write calls exist.
## Phase 11 documentation alignment — UI control room

Review date: 2026-06-25

Phase 11 builds the local UI/UX Control Room. It does not add direct Kite calls, browser-side Kite
SDK usage, public postbacks, or real broker order writes. The UI is a display/control layer over
existing backend APIs. Therefore, UI wording and actions must preserve the Kite contract below.

### Official Kite Connect sections reviewed

- Overview / response structure: https://kite.trade/docs/connect/v3/
- Authentication / login / profile / funds: https://kite.trade/docs/connect/v3/user/
- Orders: https://kite.trade/docs/connect/v3/orders/
- Market quotes and instruments: https://kite.trade/docs/connect/v3/market-quotes/
- WebSocket streaming: https://kite.trade/docs/connect/v3/websocket/
- Historical candle data: https://kite.trade/docs/connect/v3/historical/
- Margin calculation: https://kite.trade/docs/connect/v3/margins/
- Postbacks / WebHooks: https://kite.trade/docs/connect/v3/postbacks/
- Exceptions and errors: https://kite.trade/docs/connect/v3/exceptions/
- Python SDK v4: https://kite.trade/docs/pykiteconnect/v4/

### UI-specific contract requirements

- Kite APIs are not CORS-enabled for direct browser use; frontend code must call only local
  Tradeplus Pro backend endpoints.
- `api_secret`, `access_token`, `request_token`, `enctoken`, `checksum`, and authorization headers
  must never be rendered, logged, stored in frontend state, or returned by `/api/ui/*`.
- Login/profile/funds UI may show connection state, user id/status, products/order types, funds
  summaries, and required actions only from backend-safe payloads.
- Order UI must never treat an `order_id` as a fill. It must show acknowledgement versus fill
  status separately and surface pending/rejected/cancelled/complete states from backend snapshots.
- Real order placement/modification/cancellation buttons must be locked in Phase 11. The UI may
  display locked real-mode readiness and exact backend block reasons.
- UI must not expose MARKET, SL-M, MIS, CO/BO, AMO, iceberg, basket, or autoslice real controls as
  enabled actions in Phase 11.
- WebSocket connected/heartbeat indicators must not be shown as proof of valid market data. UI must
  also show freshness/quality/last tick status.
- Quote/instrument UI must handle missing keys and missing depth/OI without fabricating values.
- Historical/backtest UI must label simulation and assumption state; it must not show replay data as
  live market data.
- Postback/order-update understanding is for status semantics only. Phase 11 adds no public
  postback endpoint.
- Exceptions/rate-limit states must be displayed as backend warnings/errors; UI polling must remain
  bounded and must not turn REST quotes into a high-frequency feed.

### API limits relevant to UI polling

- Quote snapshots: 1 request/second.
- Historical candles: 3 requests/second.
- Order placement: 10 requests/second, 400/minute, 5000/day. Phase 11 still sends no real orders.
- Other endpoints: 10 requests/second.
- WebSocket: 3 connections per API key, 3000 subscriptions per socket.
- App order modification hard limit remains 10, below Zerodha's 25/order limit.

### Phase 11 affected code paths

- `backend/contracts/ui.py`, `backend/contracts/dashboard.py`, `backend/contracts/alerts.py`
- `backend/modules/ui_state/*`
- `backend/api/routes/ui_state.py`
- `backend/main.py` static frontend serving and SPA fallback
- `frontend/*`
- UI tests and docs

### Phase 11 compliance tests

- `/api/ui/*` endpoints return safe snapshots without secrets.
- Real-mode readiness returns `real_order_execution_allowed=false`.
- App shell/navigation/dashboard/alerts/safety/reports endpoints work.
- Static frontend does not contain Kite SDK imports, raw broker clients, direct token handling, or
  hidden real-order forms.
- Existing `/api`, `/health`, and `/kite/callback` routes keep working.
- Real broker execution remains locked and raw Kite write-call scan stays clean.

## Phase 12 documentation alignment - controlled real trading safety unlock

Review date: 2026-06-26.

Phase 12 introduces `REAL_CONTROLLED_1_LOT_MODE`, a session-scoped and fail-closed real-money
unlock layer. This is not unrestricted trading. All real order permission must be computed from
live gates and can become true only when a short-lived gate token, a valid unlock session, user
risk confirmation, readiness checks, reconciliation, and order-policy checks agree.

### Official Kite Connect sections reviewed

- Kite Connect v3 introduction and response structure:
  `https://kite.trade/docs/connect/v3/`
- User authentication, token exchange, profile, funds, and logout:
  `https://kite.trade/docs/connect/v3/user/`
- Orders, order book, trades, modify, cancel, and order attributes:
  `https://kite.trade/docs/connect/v3/orders/`
- Market quotes and instruments:
  `https://kite.trade/docs/connect/v3/market-quotes/`
- WebSocket streaming:
  `https://kite.trade/docs/connect/v3/websocket/`
- Historical candle data:
  `https://kite.trade/docs/connect/v3/historical/`
- Margin calculation:
  `https://kite.trade/docs/connect/v3/margins/`
- Postbacks/order updates:
  `https://kite.trade/docs/connect/v3/postbacks/`
- Exceptions and errors:
  `https://kite.trade/docs/connect/v3/exceptions/`
- Official Python SDK behavior:
  `https://kite.trade/docs/pykiteconnect/v4/`

### API limits and behavior confirmed

- Browser/frontend code must not call Kite APIs directly; Kite APIs are not CORS-enabled and the
  `api_secret` / `access_token` must never be embedded in a client.
- Access tokens expire or become invalid; `TokenException`/403 must clear real permission and
  require re-login.
- Quote responses omit requested keys when data is unavailable or an instrument is expired; Phase
  12 must never fabricate quote/depth/OI/timestamp values.
- Quote limits: `/quote` supports 500 instruments, `/quote/ohlc` 1000, `/quote/ltp` 1000. Phase
  12 must not use snapshot quotes as a high-frequency feed.
- WebSocket modes are `ltp`, `quote`, and `full`; `full` contains market depth. Heartbeats are
  not market data.
- WebSocket actions are `subscribe`, `unsubscribe`, and `mode`, keyed by instrument tokens.
- Order placement requires explicit exchange, tradingsymbol, transaction type, order type,
  quantity, product, and variety. LIMIT orders require a price; SL orders require trigger/price.
- Order placement returns an `order_id` acknowledgement only; a returned order ID is not a fill.
- The orderbook is transient daily state and must be reconciled before allowing real order writes.
- Open/pending orders may be cancelled; protective SL cancellation must be blocked unless a safe
  replacement/exit workflow exists.
- Margin APIs use JSON payloads and return margin/charge fields that can be used for pre-trade
  validation.
- Postbacks/order updates can report COMPLETE/CANCEL/REJECTED/UPDATE; Phase 12 does not add public
  postback endpoints but must model partial fills and broker state transitions.

### Required request keys for Phase 12 order writes

- Entry: `variety=regular`, `exchange=NFO`, user-selected `tradingsymbol`,
  `transaction_type=BUY`, `order_type=LIMIT`, `product=NRML`, official lot-size quantity,
  tick-rounded `price`, idempotency key, unlock-session ID, gate-token ID, and checklist ID.
- Protective SL: `transaction_type=SELL`, `order_type=SL`, `product=NRML`, filled/protected
  quantity, `trigger_price`, `price`, same selected tradingsymbol, gate token, checklist ID, and
  unlock-session ID.
- Exit/emergency exit: `transaction_type=SELL`, `order_type=LIMIT`, `product=NRML`,
  `variety=regular`, protected/active quantity, tick-rounded limit price, gate token, checklist ID,
  and unlock-session ID.
- Modify/cancel: broker order ID plus the same unlock/gate/checklist context. Protective SL cancel
  cannot be allowed without replacement or safe exit control.

### Required response fields mapped by the app

- Place/modify/cancel acknowledgement: `order_id` must be stored as broker acknowledgement only.
- Orderbook: `order_id`, `exchange_order_id`, `status`, `status_message`, `status_message_raw`,
  `exchange`, `tradingsymbol`, `instrument_token`, `order_type`, `transaction_type`, `product`,
  `quantity`, `price`, `trigger_price`, `average_price`, `filled_quantity`, `pending_quantity`,
  timestamps, and rejection messages.
- Tradebook: `order_id`, `trade_id`, `exchange_order_id`, `tradingsymbol`, `transaction_type`,
  `average_price`, `quantity`, fill timestamp when available.
- Funds/margins: available cash/live balance/net plus margin/charge totals when used.
- Profile/session: session validity, user ID, enabled exchanges/products/order types, with tokens
  and secrets redacted.

### Missing-key and error behavior

- Missing quote/order/margin keys fail closed and produce checklist blocks.
- Expired/invalid sessions disarm real mode and set session-expired/locked state.
- `OrderException`, `InputException`, `MarginException`, `NetworkException`, `DataException`, and
  unknown errors must audit the failure, avoid reporting a fill, and may enter incident lockdown.
- Real permission must be revoked when kill switch, reconciliation mismatch, manual intervention,
  session invalidation, stale data, changed contract, or market close is detected.

### WebSocket lifecycle behavior required

- A connected socket or heartbeat is not enough for real entry.
- Phase 12 requires fresh selected-option and Nifty futures data, acceptable quality, and no
  critical backlog.
- If WebSocket/data becomes unsafe during an active real trade, broker-held SL remains the primary
  protection and adaptive modifications freeze unless explicitly gate-approved.

### Quote field mapping required by this app

- Identity: prefer `exchange:tradingsymbol`; instrument token is provider subscription identity
  and can be reused.
- Latest tick fields used for readiness: last price, depth/bid/ask when in full/quote data,
  timestamp/freshness, OI if available, source mode, and quality score.
- Missing depth/OI/timestamps remain missing and block/degrade readiness according to gate rules.

### Current code paths affected

- New real-mode contracts under `backend/contracts/real_mode.py`.
- New real-mode module under `backend/modules/real_mode/`.
- New `/api/real-mode/*` routes.
- `ServiceContainer`, `backend/main.py`, route exports, app phase/version, and UI state snapshots.
- Settings governance metadata for Phase 12 real-mode settings.
- Broker execution remains the Module 3 owner; Phase 12 real-mode workflows use a mocked/controlled
  adapter in tests and do not add frontend trading logic.

### Tests that will prove compliance

- Real trading locked by default and `real_order_allowed` computed from gates.
- Exact risk phrase and backend confirmation required.
- Unlock session is session-scoped and expires on restart/logout/session expiry/market close,
  incident, kill switch, manual intervention, reconciliation mismatch, or contract change.
- Readiness blocks missing session, stale instrument master, missing selected contracts, fake/replay
  data, missing Module 1/2 readiness, missing dry-run, missing margin, reconciliation mismatch,
  manual intervention, and kill switch.
- Mocked gate-passing path allows only 1-lot BUY LIMIT entry, SELL SL protection, SELL LIMIT exit,
  and controlled aggressive SELL LIMIT emergency exit.
- MARKET, SL-M, MIS, CO/BO, more than one lot, and unselected/random contracts remain blocked.
- Returned order ID is never treated as fill; active trade starts only after broker-held SL is
  confirmed.
- Incidents, journal entries, exports, API status/readiness, and UI snapshots expose lock/armed
  states without secrets.
- Static scans confirm no real Kite order calls are made from tests or frontend code.

## Phase 13 documentation alignment - live operations hardening

Review date: 2026-06-26.

Phase 13 adds live-operations supervision, day-start and pre-market runbooks, broker latency and
rate-limit monitoring, WebSocket/order-update freshness checks, restart recovery, EOD controls,
audit integrity checks, backups, chaos drills, mock live-day simulation, and production-readiness
scoring. It must not expand real trading beyond the Phase 12 controlled 1-lot workflow.

### Official Kite Connect sections reviewed

- Overview, response/error envelope, and backend-only API usage:
  `https://kite.trade/docs/connect/v3/`
- Authentication, token exchange, profile, funds/margins, token expiry, and logout:
  `https://kite.trade/docs/connect/v3/user/`
- Orders, order book, trades, modify/cancel semantics, status fields, and broker order lifecycle:
  `https://kite.trade/docs/connect/v3/orders/`
- Margin calculation request/response behavior:
  `https://kite.trade/docs/connect/v3/margins/`
- Instruments, quote fields, depth, missing-key behavior, and quote limits:
  `https://kite.trade/docs/connect/v3/market-quotes/`
- WebSocket streaming, connection/subscription limits, modes, heartbeats, full packets, market
  depth, and text order updates:
  `https://kite.trade/docs/connect/v3/websocket/`
- Historical candle intervals, OI option, and instrument-token expiry/reuse warning:
  `https://kite.trade/docs/connect/v3/historical/`
- Postbacks/WebHooks for lifecycle understanding only; no public postback endpoint is added:
  `https://kite.trade/docs/connect/v3/postbacks/`
- Exceptions, HTTP error codes, and official API rate limits:
  `https://kite.trade/docs/connect/v3/exceptions/`
- Official Python SDK behavior for `KiteTicker`, WebSocket connectivity, order methods, and
  reconciliation method names:
  `https://kite.trade/docs/pykiteconnect/v4/`

### API limits confirmed for live operations

- WebSocket: at most 3 connections per API key and 3000 subscribed instruments per connection.
- WebSocket modes: `ltp`, `quote`, and `full`; only `full` includes market depth.
- Heartbeat: a one-byte keepalive every few seconds when no data is streamed; it is not a tick and
  cannot mark market data or order updates fresh.
- Quote snapshot limits: `/quote` 500 instruments, `/quote/ohlc` 1000, `/quote/ltp` 1000.
- Rate limits: quote 1 request/second, historical candles 3 requests/second, order placement 10
  requests/second, all other endpoints 10 requests/second.
- Order limits: 400 orders/minute, 5000 orders/day per user/API key, and at most 25 modifications
  per broker order. Phase 13 keeps the stricter application guard and does not add order expansion.

### Required request keys and protected request behavior

- Login/session health relies on the backend-held `api_key`, one-time `request_token`, `checksum`,
  and `access_token`. None may be exported, backed up, rendered, or logged in Phase 13 reports.
- Quote identity must prefer repeated `i=exchange:tradingsymbol`; instrument token remains a
  subscription identifier and may be reused after derivative expiry.
- Controlled real entry remains `regular/NFO/NRML/BUY/LIMIT/DAY`, exactly one lot, user-selected
  CE/PE symbol, tick-rounded price, valid unlock/checklist/gate context, and no second active
  real trade.
- Protective real stop remains broker-held `SELL SL` with explicit `trigger_price` and `price` for
  the filled quantity. `SELL LIMIT` is the only controlled exit/emergency-exit order type.
- Phase 13 monitors may read broker/order/session state, but must not create auto entries, pyramids,
  averaging, market orders, SL-M, MIS, CO/BO, iceberg, autoslice, public postbacks, or frontend
  trading logic.

### Required response fields for monitoring and reconciliation

- Quote/live data: `instrument_token`, `timestamp`, `last_trade_time`, `last_price`,
  `last_quantity`, `average_price`, `volume`, `buy_quantity`, `sell_quantity`, `oi`,
  `oi_day_high`, `oi_day_low`, OHLC, and `depth.buy[]`/`depth.sell[]` entries with price,
  quantity, and orders.
- WebSocket full packets: instrument token, LTP, quantities, OHLC, last-trade timestamp, OI/day OI
  extrema, exchange timestamp, and five bid plus five offer depth entries.
- Order/order-update state: `order_id`, `exchange_order_id`, `parent_order_id`, `status`,
  `status_message`, `status_message_raw`, timestamps, exchange, tradingsymbol, instrument token,
  order type, transaction type, product, quantity, price, trigger price, average price,
  filled/pending/cancelled quantities, tag, and guid.
- Postback/order-update checksum behavior was reviewed only for semantics; individual developer
  order updates should be consumed through WebSocket text updates rather than a new public
  WebHook.
- Margins/funds: available cash/live balance/net plus span, exposure, option premium, additional,
  cash, var, PnL, charges, and total when used for readiness.

### Missing-key behavior

- Quote APIs may omit requested `exchange:tradingsymbol` keys. Phase 13 readiness, latency, and
  WebSocket health must treat absent quote/depth/timestamp/OI as missing, degraded, or blocking,
  never as zero/fresh data.
- A connected WebSocket or heartbeat does not prove subscription readiness. Fresh ticks are
  required before real entry or modification-sensitive actions are allowed.
- Nullable broker timestamps, exchange order ids, and order update fields must not be converted
  into confirmation. An `order_id` remains acknowledgement only and never proves fill.

### Error behavior

- HTTP 400/input errors, 403/TokenException, 429/rate limits, 5xx/service/OMS failures,
  OrderException, MarginException, HoldingException, NetworkException, DataException, and
  GeneralException remain separate incident categories.
- 403/session expiry must disarm real mode and require a fresh login/re-readiness flow.
- Rate-limit pressure should degrade or block new entries before hard 429 failures.
- Broker/network uncertainty must fail closed; unknown position/order/protective-SL state triggers
  reconciliation or lockdown depending on severity.

### WebSocket lifecycle behavior for Phase 13

- WebSocket health has to distinguish connected-but-stale, reconnecting, disconnected, unsafe, and
  unknown states.
- Reconnect completion requires resubscription and fresh valid market data; heartbeat is ignored for
  readiness.
- Order-update freshness must combine WebSocket order updates and bounded REST reconciliation; if
  both are unavailable while a real trade is active, lockdown is required.
- No monitor may use snapshot quotes as a high-frequency substitute for the WebSocket feed.

### Quote field mapping required by this app

- Stable app identity: `exchange:tradingsymbol` plus contract attributes.
- Provider subscription identity: `instrument_token`, refreshed from the current-day instrument
  master because derivative tokens can be reused.
- Readiness-critical live fields: last price, fresh exchange/local timestamps, best bid/ask,
  five-level depth when available, spread, OI/OI day extrema when available, source mode, and
  quality/freshness classification.
- Missing bid/ask/depth/OI/timestamps are explicit blockers or warnings according to mode; they are
  not synthesized.

### Phase 13 affected code paths

- New `backend/contracts/live_ops.py` and related live-ops contract re-export modules.
- New `backend/modules/live_ops/*` service, monitors, runbooks, backup, audit, chaos, mock-day,
  parity, and readiness modules.
- New `/api/live-ops/*` routes and service-container wiring.
- Real-mode readiness gains Phase 13 production-readiness blockers while keeping real trading locked
  by default.
- Settings registry gains live-ops monitors, checklist requirements, EOD/backup/audit thresholds,
  and dangerous ignore/disable flags locked false.
- UI state and frontend add a display-only live-ops control-room surface.
- Documentation, safety regression tests, and endpoint smoke tests prove no expansion of real order
  capability.

### Tests that will prove compliance

- Day-start and pre-market checklists fail closed by default and pass only in explicit healthy mock
  scenarios.
- Broker latency, rate-limit, WebSocket, order-update, clock-drift, network, heartbeat, system,
  incident, lockdown, restart-recovery, EOD, backup, audit-integrity, chaos, mock-live-day,
  parity, safety-regression, and production-readiness rules are deterministic and safe.
- Production readiness can only return `READY_FOR_CONTROLLED_1_LOT`; `expansion_allowed` remains
  false.
- Restart invalidates unlock; unknown positions, unprotected active trades, manual intervention,
  stale order updates, missing protective SL, audit write failures, or real data uncertainty block
  arming or trigger lockdown.
- API and UI tests prove Phase 13 endpoints are safe, searchable/visible, secret-free, and display
  blockers without adding frontend trading logic.
- Static safety tests prove MARKET, SL-M, MIS, CO/BO, >1 lot, multiple real trades, public
  postbacks, quote-spam scan loops, second servers, and raw secret export remain blocked.

## Phase 14 documentation alignment - final release candidate

Review date: 2026-06-27.

Phase 14 is the final release-candidate QA, UI polish, packaging, documentation freeze, acceptance
testing, security review, performance review, and production-readiness phase. It does not add
trading logic, broker writes, unrestricted real trading, or new market-data polling behavior.

### Official Kite Connect sections reviewed

- Overview and response/API-browser constraints: `https://kite.trade/docs/connect/v3/`
- Authentication/login/token exchange/profile/funds/logout:
  `https://kite.trade/docs/connect/v3/user/`
- Orders/order book/trades/status lifecycle/modify/cancel semantics:
  `https://kite.trade/docs/connect/v3/orders/`
- Margin calculation and charges structures: `https://kite.trade/docs/connect/v3/margins/`
- Instruments, quote fields, quote limits, and missing-key behavior:
  `https://kite.trade/docs/connect/v3/market-quotes/`
- WebSocket streaming, connection/subscription limits, modes, heartbeats, market depth, and order
  update text messages: `https://kite.trade/docs/connect/v3/websocket/`
- Historical candle data, intervals, optional OI, and instrument-token expiry behavior:
  `https://kite.trade/docs/connect/v3/historical/`
- Postbacks/WebHooks for lifecycle semantics only; Phase 14 adds no public postback endpoint:
  `https://kite.trade/docs/connect/v3/postbacks/`
- Exceptions/errors/rate-limit behavior: `https://kite.trade/docs/connect/v3/exceptions/`
- Official Python SDK behavior for `KiteConnect`/`KiteTicker` naming and examples:
  `https://kite.trade/docs/pykiteconnect/v4/`

### Release-candidate API and UI decisions

- The frontend remains a local backend client only. Kite docs explicitly state Kite APIs are not
  browser/CORS endpoints and `api_secret`/`access_token` must not be embedded or exposed.
- Connection UI may show connection status, masked API key, profile summary, permission matrix,
  static-IP state, REST/WebSocket status, and instrument-master state. It must never render API
  secret, access token, request token, checksum, enctoken, or raw authorization headers.
- Order UI must keep acknowledgement, exchange receipt, fill, rejection, cancellation, and
  protective-SL states separate. A returned `order_id` remains acknowledgement only, not a fill.
- Release scripts and acceptance tests must not call real order endpoints, arm real mode, place
  orders, or fabricate live broker/market-data readiness.

### Limits reconfirmed for final release checks

- WebSocket limits: 3 connections per API key and 3000 subscriptions per connection.
- WebSocket modes: `ltp`, `quote`, `full`; only full mode carries five bid and five offer depth.
- Heartbeat is a keepalive, not market data.
- Quote limits: `/quote` 500, `/quote/ohlc` 1000, `/quote/ltp` 1000.
- Rate limits: quote 1 request/second, historical 3 requests/second, order placement 10
  requests/second, other endpoints 10 requests/second.
- Order limits: 400/minute, 5000/day, 25 modifications/order. Tradeplus Pro keeps the stricter
  internal modification guard and does not enable expansion.

### Final release safety assertions

- Real mode remains `CONTROLLED_1_LOT_ONLY`.
- Default max lots remains 1 and max active real trades remains 1.
- MARKET, SL-M, MIS, CO/BO, AMO, iceberg, basket, random strike selection, pyramiding, averaging,
  persistent unlock, and frontend trading logic remain blocked.
- Protective broker-held SL, dry-run validation, broker reconciliation, daily confirmation,
  kill-switch clearance, manual-intervention clearance, fresh live market data, selected
  contracts, lot/tick validation, funds/margins review, and Phase 13 live-ops production readiness
  remain mandatory before controlled real arming.

### Phase 14 affected code paths

- App phase/version markers, `/health`, `/api/status`, UI status badges, and module snapshots.
- Static frontend pages for connection, contracts, market data, market behaviour, trade strategy,
  broker execution, live ops, paper, backtesting, settings, alerts, and real-mode safety.
- Final release scripts: Phase 13 live-ops check and release-candidate check.
- Final docs, acceptance tests, performance/security/settings/real-mode audits, and release marker.

### Compliance tests

- Phase 14 acceptance tests prove phase 14, one backend entrypoint, core API smoke, no visible raw
  icon keys, no secrets, masked connection UI, source-labelled market-data badge, disconnected
  Zerodha not LIVE-ready, controlled one-lot only, no real expansion, dangerous order types blocked,
  protective SL/dry-run/reconciliation required, restart unlock non-persistence, Phase 13 checks,
  release scripts, docs, and no real orders in tests.
## Devil's Audit documentation alignment - release-quality repair sprint

Review date: 2026-06-27

Official Kite Connect sections reviewed before audit/remediation edits:

- Kite Connect v3 introduction, response structure, and browser/CORS/API-secret warning.
- Authentication/login flow and token exchange.
- Orders and order lifecycle.
- Market quotes and instruments.
- WebSocket streaming.
- Exceptions and errors.
- Margin calculation.
- Historical candle data.
- Postbacks/order updates.
- Official Python SDK documentation.

Contract decisions for this audit:

- Frontend must never call Kite APIs directly because Kite Connect is not browser-CORS enabled and
  the API secret/access token/request token must not be embedded or rendered client-side.
- UI/API audit scripts may inspect local state and endpoints, but must not place, modify, cancel,
  arm, or expand real orders.
- Secret audit must distinguish allowed setting key names/docs from actual plaintext credential
  values. Actual values such as API secrets, access tokens, request tokens, bearer/auth headers,
  and enctoken material must not appear in API/UI/reports/backups/logs.
- Quote and market-data readiness must be source-labelled. Disconnected Zerodha must not be
  presented as LIVE READY. Fake/replay/manual data can be usable for tests or dry-run only, never
  for real-mode arming.
- Order placement acknowledgement must not be interpreted as a fill. An active real trade remains
  blocked until a broker-held protective SL is confirmed.
- The audit must preserve controlled real mode only: user-selected CE/PE, one lot, one active trade,
  BUY LIMIT entry, SELL SL protection, SELL LIMIT exit/emergency exit, session-scoped unlock, daily
  confirmation, dry-run validation, broker reconciliation, kill switch, and live-ops readiness.
- MARKET, SL-M, MIS, CO, BO, random strike scanning, automatic strike selection, duplicate backend
  apps, persistent unlock, and frontend trading decisions remain prohibited.

Tests/audits proving compliance:

- Devil's audit tests verify module registration, API truth, safety invariants, placeholder
  boundaries, UI quality, secret safety, no real expansion, and final trust level.
- PowerShell audit scripts produce markdown/JSON/HTML reports without calling any real order
  endpoint.
