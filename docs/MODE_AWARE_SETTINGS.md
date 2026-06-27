# Mode-Aware Settings

`ModeAwareSettingsFilter` exposes settings relevant to each mode:

- `BACKTEST`: datasets, schema validation, starting balance, fill/slippage/charges assumptions,
  same-candle handling, result folders.
- `PAPER`: paper balance, selected contracts/lots, fill model, latency/slippage/charges, result
  folders, paper reset/readiness settings.
- `DRY_RUN`: selected contracts/lots, broker execution mode, dry-run validation, order policy,
  tick/lot/freshness/depth checks, real lock state.
- `REAL`: connection/session/static-IP review, risk settings, dry-run validation, reconciliation,
  kill switch, and real-mode checklist. Phase 10 shows review metadata only; real execution stays
  locked.

`ModeSwitchGuard` blocks unsafe switching when active/pending paper or real orders exist, broker
state is unknown, reconciliation/manual intervention/kill switch is unresolved, imports/profiles
are pending, a backtest is running, or data replay would be treated as real.
