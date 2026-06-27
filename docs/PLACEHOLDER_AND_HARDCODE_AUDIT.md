# Placeholder and Hardcode Audit

Generated: 2026-06-27T09:15:07

## Summary

{
  "CRITICAL": 0,
  "HIGH": 0,
  "MEDIUM": 0,
  "LOW": 0
}

## Suspicious Samples

| severity | path | line | text |
| --- | --- | --- | --- |
| LOW | backend/modules/backtesting/service.py | 132 | raise ValueError(&quot;Manual signal adapter is not implemented in Phase 6.&quot;) |
| LOW | backend/modules/broker_execution/adapters.py | 90 | return [] |
| LOW | backend/modules/broker_execution/adapters.py | 93 | return [] |
| LOW | backend/modules/broker_execution/adapters.py | 96 | return [] |
| LOW | backend/modules/broker_execution/adapters.py | 99 | return {} |
| LOW | backend/modules/broker_execution/adapters.py | 420 | return [] |
| LOW | backend/modules/broker_execution/adapters.py | 423 | return [] |
| LOW | backend/modules/broker_execution/adapters.py | 426 | return [] |
| LOW | backend/modules/broker_execution/adapters.py | 429 | return {} |
| LOW | backend/modules/broker_execution/service.py | 386 | dummy = BrokerOrderRequest( |
| LOW | backend/modules/broker_execution/service.py | 405 | result = self.real_adapter.place_order(dummy) |
| LOW | backend/modules/broker_execution/validation.py | 164 | return [] |
| LOW | backend/modules/connection/adapters.py | 217 | return {} |
| LOW | backend/modules/connection/adapters.py | 224 | return [] |
| LOW | backend/modules/connection/websocket.py | 48 | return [] |
| LOW | backend/modules/connection/websocket.py | 50 | return [] |
| LOW | backend/modules/market_data/candle_builder.py | 26 | return [] |
| LOW | backend/modules/market_data/candle_builder.py | 30 | return [] |
| LOW | backend/modules/market_data/gap_detection.py | 22 | return {} |
| LOW | backend/modules/market_data/manager.py | 406 | &quot;Trade strategy is not implemented.&quot;, |
| LOW | backend/modules/market_data/repair.py | 14 | raise NotImplementedError(&quot;Reliable candle repair data is unavailable&quot;) |
| LOW | backend/modules/market_data/tick_normalizer.py | 133 | return {} |
| LOW | backend/modules/settings/defaults.py | 352 | return [], [AppMode.BACKTEST, AppMode.PAPER, AppMode.DRY_RUN, AppMode.REAL] |
| LOW | backend/modules/settings/service.py | 485 | return [] |
| MEDIUM | BUILD_PHASE_STATUS.md | 19 | - Replaced the placeholder frontend with a static dependency-free Control Room SPA served by the |
| LOW | docs/API_CONTRACTS.md | 25 | confidence values, reasons, data quality, and generation time. Placeholder permission is |
| LOW | docs/API_CONTRACTS.md | 28 | SL/target placeholders, exit state, reasons, and generation time. Placeholder readiness is |
| LOW | docs/ARCHITECTURE_DECISIONS.md | 51 | Core behavior, domain contracts, placeholder modules, and API routes are separated under |
| LOW | docs/ARCHITECTURE_DECISIONS.md | 55 | ## AD-011 — Placeholder service pattern |
| LOW | docs/ARCHITECTURE_DECISIONS.md | 57 | Later-phase modules expose typed status and safe placeholder outputs. They perform no network, |
| LOW | docs/BACKTEST_STRATEGY_ADAPTERS.md | 6 | - `Module1Module2Adapter`: calls existing placeholders and therefore returns NO_TRADE/NOT_READY. |
| LOW | docs/BACKTESTING_ENGINE.md | 12 | mutates the paper account. Module 1/2 remains a no-trade placeholder; deterministic fixture |
| LOW | docs/DATA_FRESHNESS_ENGINE.md | 4 | post-market, market-closed, weekend, and a holiday placeholder. During market hours, futures and |
| LOW | docs/FINAL_SECURITY_REVIEW.md | 8 | - Settings responses use credential-vault placeholders and masking. |
| LOW | docs/MARKET_DATA_RECONNECT_AND_BACKLOG.md | 9 | repair is an explicit placeholder and never fabricates data. Future exits must use the latest |
| LOW | docs/PHASE0_EXISTING_FILE_RECONCILIATION.md | 19 | | `.gitignore` | Already ignored `.venv`, `.env`, Python caches, logs, reports, Node modules, and test output. | Preserved those protections and refined ignored generated folders so `.gitkeep` placeholders remain visible to Git. | |
| LOW | docs/PHASE0_EXISTING_FILE_RECONCILIATION.md | 34 | - `frontend/index.html`: originally a static Phase 0 placeholder; now a static control-room SPA served by the backend. |
| LOW | docs/PHASE0_EXISTING_FILE_RECONCILIATION.md | 39 | - Institutional placeholder folders: `config`, `data`, `logs`, `reports`, and `tools`. |
| LOW | docs/PHASE14_REPO_AUDIT.md | 21 | - Older docs still described the frontend as a placeholder. |
| LOW | docs/PLACEHOLDER_AND_HARDCODE_AUDIT.md | 1 | # Placeholder and Hardcode Audit |
| LOW | docs/PLACEHOLDER_AND_HARDCODE_AUDIT.md | 18 | | LOW | backend/modules/backtesting/service.py | 132 | raise ValueError(&amp;quot;Manual signal adapter is not implemented in Phase 6.&amp;quot;) | |
| LOW | docs/PLACEHOLDER_AND_HARDCODE_AUDIT.md | 19 | | LOW | backend/modules/broker_execution/adapters.py | 90 | return [] | |
| LOW | docs/PLACEHOLDER_AND_HARDCODE_AUDIT.md | 20 | | LOW | backend/modules/broker_execution/adapters.py | 93 | return [] | |
| LOW | docs/PLACEHOLDER_AND_HARDCODE_AUDIT.md | 21 | | LOW | backend/modules/broker_execution/adapters.py | 96 | return [] | |
| LOW | docs/PLACEHOLDER_AND_HARDCODE_AUDIT.md | 22 | | LOW | backend/modules/broker_execution/adapters.py | 99 | return {} | |
| LOW | docs/PLACEHOLDER_AND_HARDCODE_AUDIT.md | 23 | | LOW | backend/modules/broker_execution/adapters.py | 420 | return [] | |
| LOW | docs/PLACEHOLDER_AND_HARDCODE_AUDIT.md | 24 | | LOW | backend/modules/broker_execution/adapters.py | 423 | return [] | |
| LOW | docs/PLACEHOLDER_AND_HARDCODE_AUDIT.md | 25 | | LOW | backend/modules/broker_execution/adapters.py | 426 | return [] | |
| LOW | docs/PLACEHOLDER_AND_HARDCODE_AUDIT.md | 26 | | LOW | backend/modules/broker_execution/adapters.py | 429 | return {} | |
| LOW | docs/PLACEHOLDER_AND_HARDCODE_AUDIT.md | 27 | | LOW | backend/modules/broker_execution/service.py | 386 | dummy = BrokerOrderRequest( | |
| LOW | docs/PLACEHOLDER_AND_HARDCODE_AUDIT.md | 28 | | LOW | backend/modules/broker_execution/service.py | 405 | result = self.real_adapter.place_order(dummy) | |
| LOW | docs/PLACEHOLDER_AND_HARDCODE_AUDIT.md | 29 | | LOW | backend/modules/broker_execution/validation.py | 164 | return [] | |
| LOW | docs/PLACEHOLDER_AND_HARDCODE_AUDIT.md | 30 | | LOW | backend/modules/connection/adapters.py | 217 | return {} | |
| LOW | docs/PLACEHOLDER_AND_HARDCODE_AUDIT.md | 31 | | LOW | backend/modules/connection/adapters.py | 224 | return [] | |
| LOW | docs/PLACEHOLDER_AND_HARDCODE_AUDIT.md | 32 | | LOW | backend/modules/connection/websocket.py | 48 | return [] | |
| LOW | docs/PLACEHOLDER_AND_HARDCODE_AUDIT.md | 33 | | LOW | backend/modules/connection/websocket.py | 50 | return [] | |
| LOW | docs/PLACEHOLDER_AND_HARDCODE_AUDIT.md | 34 | | LOW | backend/modules/market_data/candle_builder.py | 26 | return [] | |
| LOW | docs/PLACEHOLDER_AND_HARDCODE_AUDIT.md | 35 | | LOW | backend/modules/market_data/candle_builder.py | 30 | return [] | |
| LOW | docs/PLACEHOLDER_AND_HARDCODE_AUDIT.md | 36 | | LOW | backend/modules/market_data/gap_detection.py | 22 | return {} | |
| LOW | docs/PLACEHOLDER_AND_HARDCODE_AUDIT.md | 37 | | LOW | backend/modules/market_data/manager.py | 406 | &amp;quot;Trade strategy is not implemented.&amp;quot;, | |
| LOW | docs/PLACEHOLDER_AND_HARDCODE_AUDIT.md | 38 | | LOW | backend/modules/market_data/repair.py | 14 | raise NotImplementedError(&amp;quot;Reliable candle repair data is unavailable&amp;quot;) | |
| LOW | docs/PLACEHOLDER_AND_HARDCODE_AUDIT.md | 39 | | LOW | backend/modules/market_data/tick_normalizer.py | 133 | return {} | |
| LOW | docs/PLACEHOLDER_AND_HARDCODE_AUDIT.md | 40 | | LOW | backend/modules/settings/defaults.py | 352 | return [], [AppMode.BACKTEST, AppMode.PAPER, AppMode.DRY_RUN, AppMode.REAL] | |
| LOW | docs/PLACEHOLDER_AND_HARDCODE_AUDIT.md | 41 | | LOW | backend/modules/settings/service.py | 485 | return [] | |
| LOW | docs/PLACEHOLDER_AND_HARDCODE_AUDIT.md | 42 | | MEDIUM | BUILD_PHASE_STATUS.md | 19 | - Replaced the placeholder frontend with a static dependency-free Control Room SPA served by the | |
| LOW | docs/PLACEHOLDER_AND_HARDCODE_AUDIT.md | 43 | | LOW | docs/API_CONTRACTS.md | 25 | confidence values, reasons, data quality, and generation time. Placeholder permission is | |
| LOW | docs/PLACEHOLDER_AND_HARDCODE_AUDIT.md | 44 | | LOW | docs/API_CONTRACTS.md | 28 | SL/target placeholders, exit state, reasons, and generation time. Placeholder readiness is | |
| LOW | docs/PLACEHOLDER_AND_HARDCODE_AUDIT.md | 45 | | LOW | docs/ARCHITECTURE_DECISIONS.md | 51 | Core behavior, domain contracts, placeholder modules, and API routes are separated under | |
| LOW | docs/PLACEHOLDER_AND_HARDCODE_AUDIT.md | 46 | | LOW | docs/ARCHITECTURE_DECISIONS.md | 55 | ## AD-011 — Placeholder service pattern | |
| LOW | docs/PLACEHOLDER_AND_HARDCODE_AUDIT.md | 47 | | LOW | docs/ARCHITECTURE_DECISIONS.md | 57 | Later-phase modules expose typed status and safe placeholder outputs. They perform no network, | |
| LOW | docs/PLACEHOLDER_AND_HARDCODE_AUDIT.md | 48 | | LOW | docs/BACKTEST_STRATEGY_ADAPTERS.md | 6 | - `Module1Module2Adapter`: calls existing placeholders and therefore returns NO_TRADE/NOT_READY. | |
| LOW | docs/PLACEHOLDER_AND_HARDCODE_AUDIT.md | 49 | | LOW | docs/BACKTESTING_ENGINE.md | 12 | mutates the paper account. Module 1/2 remains a no-trade placeholder; deterministic fixture | |
| LOW | docs/PLACEHOLDER_AND_HARDCODE_AUDIT.md | 50 | | LOW | docs/DATA_FRESHNESS_ENGINE.md | 4 | post-market, market-closed, weekend, and a holiday placeholder. During market hours, futures and | |
| LOW | docs/PLACEHOLDER_AND_HARDCODE_AUDIT.md | 51 | | LOW | docs/FINAL_SECURITY_REVIEW.md | 8 | - Settings responses use credential-vault placeholders and masking. | |
| LOW | docs/PLACEHOLDER_AND_HARDCODE_AUDIT.md | 52 | | LOW | docs/MARKET_DATA_RECONNECT_AND_BACKLOG.md | 9 | repair is an explicit placeholder and never fabricates data. Future exits must use the latest | |
| LOW | docs/PLACEHOLDER_AND_HARDCODE_AUDIT.md | 53 | | LOW | docs/PHASE0_EXISTING_FILE_RECONCILIATION.md | 19 | | `.gitignore` | Already ignored `.venv`, `.env`, Python caches, logs, reports, Node modules, and test output. | Preserved those protections and refined ignored generated folders so |
| LOW | docs/PLACEHOLDER_AND_HARDCODE_AUDIT.md | 54 | | LOW | docs/PHASE0_EXISTING_FILE_RECONCILIATION.md | 34 | - `frontend/index.html`: originally a static Phase 0 placeholder; now a static control-room SPA served by the backend. | |
| LOW | docs/PLACEHOLDER_AND_HARDCODE_AUDIT.md | 55 | | LOW | docs/PHASE0_EXISTING_FILE_RECONCILIATION.md | 39 | - Institutional placeholder folders: `config`, `data`, `logs`, `reports`, and `tools`. | |
| LOW | docs/PLACEHOLDER_AND_HARDCODE_AUDIT.md | 56 | | LOW | docs/PHASE14_REPO_AUDIT.md | 21 | - Older docs still described the frontend as a placeholder. | |
| LOW | docs/PLACEHOLDER_AND_HARDCODE_AUDIT.md | 57 | | LOW | docs/PLACEHOLDER_AND_HARDCODE_AUDIT.md | 1 | # Placeholder and Hardcode Audit | |

## Findings

_No rows._
