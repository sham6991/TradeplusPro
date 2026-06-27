# Final Phase Map

- Phase 0: project bootstrap and scripts.
- Phase 1: architecture contracts and service container.
- Phase 2: schema, CSV mapping, validation, safety gates.
- Phase 3: Zerodha connection/session/instrument/permission foundation.
- Phase 4: market data, ticks, candles, freshness, quality, replay.
- Phase 5: paper broker, ledger, fills, charges, reports.
- Phase 6: backtesting, no-lookahead, reports, reliability.
- Phase 7: market behaviour permissions.
- Phase 8: trade strategy thesis/readiness/plans.
- Phase 9: broker execution dry-run/fake, state, safety, kill switch.
- Phase 10: settings governance.
- Phase 11: UI Control Room.
- Phase 12: controlled real-mode safety unlock.
- Phase 13: live operations hardening.
- Phase 14: release candidate, QA, scripts, docs, acceptance tests.

Final module boundary: frontend displays backend state only; Module 3 owns execution; RealModeService
gates controlled real actions; LiveOpsService gates production readiness.
