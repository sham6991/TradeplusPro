# Connection Permission Matrix

The central manager computes one permission matrix. Other modules must consume it instead of
inventing their own connection rules.

| Permission | Phase 3 behavior |
|---|---|
| `zerodha_configured` | True when API key and secret are present in memory |
| `zerodha_connected` | True when a backend access token exists |
| `session_valid` | True only after successful profile validation |
| `instrument_master_available` | True when cached/fetched rows exist |
| `instrument_master_fresh` | True only for today's cache |
| `websocket_available` | Ticker credential handle is preparable; no streaming client exists |
| `historical_fetch_allowed` | Requires a valid session |
| `backtest_csv_allowed` | True; Phase 2 schema preparation needs no broker |
| `backtest_zerodha_historical_allowed` | Requires valid session and instrument metadata |
| `dry_run_order_validation_allowed` | Structure-only validation remains available |
| `dry_run_margin_check_allowed` | False |
| `paper_live_allowed` | False until market-data and paper-broker phases |
| `paper_replay_allowed` | False |
| `real_order_allowed` | Always false in Phase 3 |

Capability flags permit profile, margins, instruments, historical data, and ticker construction
only after a valid session. Order placement, modification, cancellation, positions, and orderbook
capabilities are false.

Static-IP confirmation cannot override the Phase 3 order lock. The real-order block reason is:
“Real order placement locked until broker execution safety phase.”
