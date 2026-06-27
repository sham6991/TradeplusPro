# Final Settings Audit

Phase 14 reviewed settings defaults and registry behavior.

Confirmed safe defaults:

- `real_trading_enabled=false`
- `real_order_execution_enabled=false`
- `real_order_placement_locked=true`
- `max_lots_per_real_trade=1`
- `max_active_real_trades=1`
- `allow_market_orders=false`
- `allow_sl_m_orders=false`
- `allow_real_market_order=false`
- `allow_real_sl_m_order=false`
- `allow_real_mis=false`
- `allow_real_co_bo=false`
- `allow_real_multiple_active_trades=false`
- `allow_real_random_contract=false`
- `allow_real_persistent_unlock=false`
- `allow_real_frontend_order_logic=false`
- `allow_real_expansion_phase13=false`
- `protective_sl_required_after_fill=true`
- `dry_run_order_validation_enabled=true`
- `real_reconciliation_required_before_entry=true`
- `real_mode_unlock_requires_daily_confirmation=true`
- `production_readiness_required_for_real_arm=true`

Secrets remain classified as secret/sensitive and are masked in settings responses and exports.
Import/export flows do not provide a bypass for phase-locked dangerous real settings.
