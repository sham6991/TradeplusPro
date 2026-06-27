# Phase 0 Existing File Reconciliation

Review date: 2026-06-19

## Why this note exists

The workspace was not completely empty when Phase 0 began. Seven untracked root files already
existed. They were inspected before implementation and were treated as a provisional bootstrap,
not discarded as an unrelated application.

Git had no commits, so there was no historical baseline to diff against. This note records the
observed starting purpose of each file and how Phase 0 reconciled it.

## Pre-existing files and treatment

| File | Starting state | Phase 0 treatment |
|---|---|---|
| `.env.example` | Contained the app name, development host/port, callback path, and four execution-mode defaults. | Preserved those entries and added every required safety/governance default. No secrets were added. |
| `.gitignore` | Already ignored `.venv`, `.env`, Python caches, logs, reports, Node modules, and test output. | Preserved those protections and refined ignored generated folders so `.gitkeep` placeholders remain visible to Git. |
| `README.md` | Already described Tradeplus Pro, the Phase 0 boundary, quick-start commands, and safe execution state. | Preserved that purpose and corrected/expanded Windows execution-policy and static-frontend guidance. |
| `pyproject.toml` | Already defined the package, FastAPI/Pydantic/Uvicorn runtime, Phase 0 dev tools, pytest, Ruff, mypy, and Bandit configuration. | Preserved the selected stack. Added a mypy test exclusion and upgraded pytest/pytest-asyncio after the vulnerability audit found CVE-2025-71176 in pytest 8.4.2. |
| `requirements-lock.txt` | Contained a package snapshot referring to an editable project install, although no `.venv` existed in the workspace. | Regenerated from the actual dedicated `.venv`; it now records pytest 9.1.1 and pytest-asyncio 1.4.0 and contains no Kite SDK. |
| `BUILD_PHASE_STATUS.md` | Provisional text claimed implementation files existed but stated installation and validation were pending. It also contained malformed punctuation encoding. | Rewritten at the same path because it was explicitly a provisional status document. It now contains exact files, commands, versions, results, risks, and Phase 1 readiness. |
| `NEXT_CODEX_HANDOFF.md` | Provisional handoff with intended commands and Phase 1 direction, pending validation. | Rewritten at the same path because the document's purpose is to reflect current state. Its original constraints were retained and expanded with exact results and a copy-ready Phase 1 prompt. |

No pre-existing file was deleted. The two status documents were intentionally replaced in content
because their own text identified them as provisional and required finalization. Their original
purpose and restrictions remain represented in the finalized versions.

## New implementation added around the existing bootstrap

- `app/`: central settings and typed canonical contracts.
- `backend/main.py`: the only FastAPI server.
- `frontend/index.html`: originally a static Phase 0 placeholder; now a static control-room SPA served by the backend.
- `scripts/`: repeatable Windows setup, run, test, doctor, and verification commands.
- `tests/`: API, settings, contract, structure, and safety-lock tests.
- `docs/`: required specifications, architecture decisions, audit, setup, testing, security,
  phase plan, and Kite Connect contract notes.
- Institutional placeholder folders: `config`, `data`, `logs`, `reports`, and `tools`.

## Reconciliation verification

- All seven original root paths still exist.
- Git still reports no commits; no user history was rewritten.
- Exactly one Python file constructs a FastAPI application: `backend/main.py`.
- No `kiteconnect` import, broker client, `.place_order(` call, live-feed implementation, or
  credential file exists.
- Phase 0 rejects unsafe runtime settings instead of merely defaulting them off.
- The regenerated lock file passes `pip check` and `pip-audit`.
- All required scripts parse successfully in PowerShell.
- `scripts/verify_phase0.ps1` passes the complete project gate.
