# Project Structure

The seven pre-existing root bootstrap files were preserved and reconciled during Phase 0. See
`PHASE0_EXISTING_FILE_RECONCILIATION.md`.

## Phase 1 structure

```text
TradeplusPro/
|-- app/
|   |-- settings.py              # single environment-backed settings source
|   `-- contracts.py             # compatibility exports
|-- backend/
|   |-- main.py                  # only FastAPI app entry point
|   |-- api/
|   |   |-- dependencies.py      # app-owned container dependency
|   |   `-- routes/              # health, status, modules, settings, safety
|   |-- core/
|   |   |-- app_context.py       # explicit startup/shutdown lifecycle
|   |   |-- app_state.py         # central state composition
|   |   |-- service_container.py # one module service registry
|   |   |-- audit.py             # safe in-memory audit service
|   |   `-- enums/config/safety/responses/time helpers
|   |-- contracts/               # domain-split immutable Pydantic contracts
|   `-- modules/
|       |-- schema/              # registry, aliases, detector, mapper, parser,
|       |                        # normalizer, validator, quality, and gates
|       `-- ...                  # trading services remain locked/placeholders
|-- frontend/index.html          # static control-room SPA served by backend
|-- docs/                        # specifications, decisions, audits, handoffs
|-- scripts/                     # Windows setup/run/test/doctor/verification
|-- tests/                       # Phase 0 and Phase 1 safety/architecture tests
|-- config/ data/ logs/ reports/ tools/
|-- .venv/
|-- pyproject.toml
|-- BUILD_PHASE_STATUS.md
`-- NEXT_CODEX_HANDOFF.md
```

There is no `package.json`, second frontend server, database, or alternate backend. Schema routes
remain in `backend/api/routes/schema.py`. Phase 3 adds `backend/modules/connection/`,
`backend/api/routes/connection.py`, `backend/api/routes/kite.py`, connection/instrument contracts,
and security/masking helpers. Documented Kite REST calls are isolated to the connection adapter;
no broker SDK is installed.
`SchemaService` and `ConnectionService` are both owned by the existing container.

Phase 4 adds `backend/modules/connection/websocket.py`, the expanded
`backend/modules/market_data/` engine, candle/subscription contracts, market-data/data-health
routes, Phase 4 tests, and eight market-data design documents. No second server or frontend
process was added.

Phase 5 adds paper account/order/report contracts, `backend/modules/paper_broker/`,
`backend/api/routes/paper.py`, Phase 5 tests, paper design documents, and project-local report
exports. The existing `backend.main:app` and service container remain the only server/runtime.

Phase 6 expands `backend/modules/backtesting/` with dataset, alignment, clock, guard, adapter,
fill/SL, runner, metrics, and exporter components; adds backtest contracts/routes/tests/docs; and
retains the same single app and service container.

Phase 7 expands `backend/modules/market_behaviour/` with canonical context adapters, pre-market,
session/gap/opening-range, structure/regime/bias/playbook, confidence, and safety-filter
components. Contracts live in `backend/contracts/market_behaviour.py`, `market_context.py`,
`playbooks.py`, and `market_reasoning.py`; routes remain under the single FastAPI app.
# Phase 8 additions

- `backend/contracts/trade_strategy.py` plus thesis/management/exit/review/instruction exports.
- `backend/modules/trade_strategy/`: context, thesis, entry, planning, management, adapters,
  post-trade review, and service facade.
- `backend/api/routes/trade_strategy.py`.
- Phase 8 strategy documentation and tests under `docs/` and `tests/`.
# Phase 9 additions

Broker contracts live under `backend/contracts/broker_*`, `execution_events.py`,
`reconciliation.py`, and `kill_switch.py`. Execution implementation lives in
`backend/modules/broker_execution/`; routes are in `backend/api/routes/broker_execution.py`.
Phase 9 tests use `tests/phase9_helpers.py` and `tests/test_phase9_*.py`.
# Phase 10 additions

Module 9 settings governance lives in `backend/modules/settings/`:

- `registry.py`, `defaults.py`, `duplicate_detector.py`
- `validator.py`, `dependency.py`, `safety_guard.py`, `mode_filter.py`
- `wizard.py`, `profiles.py`, `search.py`, `review.py`
- `import_export.py`, `reset.py`, `audit.py`, `explanations.py`, `ui_adapter.py`

Contracts are in `backend/contracts/settings.py` plus profile/wizard/review/audit re-export
modules. API routes are in `backend/api/routes/settings.py`. Phase 10 tests live in
`tests/test_phase10_settings_governance.py`.

# Phase 11 additions

- `backend/contracts/dashboard.py` and `backend/contracts/alerts.py`.
- `backend/modules/ui_state/` with alert, dashboard, report, action, and snapshot composition.
- `backend/api/routes/ui_state.py`.
- `frontend/index.html` as the full static Control Room SPA.
- UI docs under `docs/UI_*.md`.
- Phase 11 tests in `tests/test_phase11_ui_control_room.py`.

# Phase 12 additions

- `backend/contracts/real_mode.py`.
- `backend/modules/real_mode/` with adapter, gate, and service.
- `backend/api/routes/real_mode.py`.
- Phase 12 real-mode docs under `docs/REAL_*.md`.
- Phase 12 tests in `tests/test_phase12_real_mode.py`.
# Phase 14 release-candidate additions

- `VERSION` and `RELEASE_CANDIDATE.md`: RC version and safety metadata.
- `scripts/check_phase13_live_ops.ps1`: safe live-ops verification against a running local server.
- `scripts/final_release_check.ps1`: doctor, tests, frontend-if-present, API smoke, secret, docs,
  and safety-policy checks.
- `docs/FINAL_*.md`, `docs/PHASE14_REPO_AUDIT.md`, and `docs/PERFORMANCE_REVIEW.md`: final
  operator/security/release documentation.
- `tests/test_phase14_*.py`: final acceptance, UI, scripts, secret, real-mode, API, and Phase 13
  check coverage.
