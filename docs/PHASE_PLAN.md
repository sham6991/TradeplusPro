# Delivery Phase Plan

1. **Phase 0:** bootstrap, repository audit, environment, controls, and smoke tests.
2. **Phase 1:** architecture contracts and one shared service container/app context.
3. **Phase 2:** canonical schemas, validation, and provider-boundary mapping.
4. **Phase 3:** one local server and one Zerodha connection/session manager.
5. **Phase 4:** WebSocket-first market data, freshness, quality, and candle engine.
6. **Phase 5:** institutional paper broker simulator.
7. **Phase 6:** historical backtesting, no-lookahead, adapters, simulation, and evidence reports.
8. **Phase 7:** Market Behaviour Engine with explainable permission output.
9. **Phase 8:** Trade Strategy Engine with guarded entry/exit thesis.
10. **Phase 9:** Broker Execution in dry-run only with validation and idempotency.
11. **Phase 10:** paper integration, accounting, audit, and reports.
12. **Phase 11:** UI Control Room connected to backend state.
13. **Phase 12:** central settings governance and dangerous-setting workflows.
14. **Phase 13:** integration, state-machine, recovery, and E2E tests.
15. **Phase 14:** real-mode safety gates, preflight, confirmations, and kill switch.
16. **Phase 15:** final hardening, security review, operations, and release evidence.

Each phase must update `BUILD_PHASE_STATUS.md` and `NEXT_CODEX_HANDOFF.md`. Advancing a phase is an
explicit user decision, not an automatic continuation.
