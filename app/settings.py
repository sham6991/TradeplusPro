"""Central, safe-by-default settings source through Phase 7."""

from __future__ import annotations

import os
from functools import lru_cache

from dotenv import load_dotenv
from pydantic import BaseModel, ConfigDict, Field, model_validator


def _env_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _env_int(name: str, default: int) -> int:
    return int(os.getenv(name, str(default)))


class Settings(BaseModel):
    """Single settings source. Dangerous capabilities are locked off."""

    model_config = ConfigDict(frozen=True)

    app_name: str = "Tradeplus Pro"
    environment: str = "development"
    local_server_host: str = "127.0.0.1"
    local_server_port: int = Field(default=8000, ge=1024, le=65535)
    kite_callback_path: str = "/kite/callback"

    real_trading_enabled: bool = False
    paper_trading_enabled: bool = False
    backtest_enabled: bool = False
    dry_run_enabled: bool = True

    allow_market_orders: bool = False
    allow_sl_m_orders: bool = False
    allow_mis_orders: bool = False
    allow_cover_orders: bool = False
    allow_bracket_orders: bool = False
    allow_multiple_active_trades: bool = False
    disable_protective_sl: bool = False
    disable_schema_validation: bool = False
    disable_dry_run_validation: bool = False

    single_local_server_enabled: bool = True
    single_instance_lock_enabled: bool = True
    canonical_schema_required: bool = True
    dangerous_settings_hidden_by_default: bool = True

    schema_validation_required: bool = True
    global_canonical_schema_enabled: bool = True
    block_real_trading_on_schema_mismatch: bool = True
    block_paper_trading_on_critical_schema_mismatch: bool = True
    block_backtest_on_missing_required_fields: bool = True
    mapping_high_confidence_threshold: int = Field(default=90, ge=80, le=100)
    mapping_medium_confidence_threshold: int = Field(default=70, ge=50, le=89)
    require_user_confirmation_for_medium_mapping: bool = True
    require_user_confirmation_for_indicator_columns: bool = True
    use_uploaded_indicators: bool = False
    recalculate_indicators_internally: bool = True
    allow_timezone_assumption_for_indian_market: bool = True
    default_market_timezone: str = "Asia/Kolkata"
    allow_forward_fill_context_data: bool = True
    allow_forward_fill_execution_data: bool = False
    block_trade_if_execution_candle_missing: bool = True

    save_api_credentials: bool = False
    auto_open_login_browser: bool = False
    manual_login_url_copy_fallback: bool = True
    validate_session_on_startup: bool = True
    validate_session_before_real_order: bool = True
    require_static_ip_for_real_orders: bool = True
    allow_user_override_static_ip_warning: bool = False
    static_ip_status_manual_confirmation: bool = False
    expected_static_ip: str | None = None
    instrument_master_fetch_on_startup: bool = False
    instrument_master_cache_folder: str = "data/instruments"
    websocket_auto_connect_after_login: bool = False
    websocket_auto_reconnect_enabled: bool = False
    mask_secrets_in_ui: bool = True
    mask_secrets_in_logs: bool = True
    encrypt_api_credentials: bool = True
    store_secrets_unencrypted: bool = False
    expose_access_token_to_frontend: bool = False
    expose_api_secret_to_frontend: bool = False

    websocket_primary_enabled: bool = True
    market_data_source_mode: str = "DISABLED"
    selected_option_mode: str = "full"
    nifty_futures_mode: str = "quote"
    nifty_spot_mode: str = "quote"
    banknifty_mode: str = "quote"
    max_websocket_callback_ms: int = Field(default=10, ge=1, le=1000)
    max_latest_store_update_ms: int = Field(default=20, ge=1, le=1000)
    max_active_trade_check_ms: int = Field(default=100, ge=1, le=5000)
    max_entry_trigger_check_ms: int = Field(default=200, ge=1, le=5000)
    max_candle_builder_lag_ms: int = Field(default=1000, ge=10, le=60000)
    ui_update_interval_ms: int = Field(default=500, ge=100, le=10000)
    critical_queue_max_size: int = Field(default=1000, ge=10, le=100000)
    candle_queue_max_size: int = Field(default=5000, ge=10, le=100000)
    ui_queue_max_size: int = Field(default=500, ge=10, le=100000)
    audit_queue_max_size: int = Field(default=5000, ge=10, le=100000)
    drop_old_noncritical_ticks_on_backlog: bool = True
    coalesce_ticks_by_instrument: bool = True
    block_new_entries_on_serious_backlog: bool = True
    block_new_entries_on_data_quality_below: int = Field(default=85, ge=50, le=100)
    block_new_entries_on_critical_quality_below: int = Field(default=70, ge=0, le=84)
    clock_drift_warning_seconds: int = Field(default=2, ge=1, le=60)
    clock_drift_block_seconds: int = Field(default=5, ge=2, le=120)
    reconnect_enabled: bool = True
    quote_snapshot_after_reconnect: bool = True
    data_recorder_enabled: bool = False
    tick_memory_retention_minutes: int = Field(default=60, ge=1, le=1440)
    candle_retention_count_per_instrument: int = Field(default=500, ge=10, le=10000)
    replay_mode_enabled_in_development: bool = True
    replay_mode_enabled_in_real: bool = False
    disable_data_freshness_checks: bool = False
    disable_backlog_blocking: bool = False
    disable_clock_drift_block: bool = False
    allow_unbounded_tick_queue: bool = False
    allow_live_trading_with_stale_data: bool = False
    allow_real_mode_replay_ticks: bool = False

    paper_initial_balance: float = Field(default=100000, gt=0)
    paper_balance_reset_enabled: bool = True
    paper_reset_requires_no_active_trade: bool = True
    paper_fill_model: str = "REALISTIC"
    paper_charges_enabled: bool = True
    paper_net_pnl_required: bool = True
    paper_auto_save_after_each_trade: bool = True
    paper_auto_save_at_session_end: bool = True
    paper_partial_fill_simulation_enabled: bool = True
    paper_latency_simulation_enabled: bool = True
    paper_sl_limit_miss_simulation_enabled: bool = True
    paper_depth_based_fills_enabled: bool = True
    paper_ltp_fallback_enabled: bool = True
    paper_ltp_fallback_allowed_for_real_readiness: bool = False
    normal_slippage_ticks: int = Field(default=1, ge=0, le=20)
    high_volatility_slippage_ticks: int = Field(default=3, ge=0, le=50)
    emergency_exit_slippage_ticks: int = Field(default=5, ge=0, le=100)
    ltp_fallback_slippage_ticks: int = Field(default=2, ge=0, le=50)
    paper_order_ack_delay_ms_min: int = Field(default=100, ge=0, le=10000)
    paper_order_ack_delay_ms_max: int = Field(default=300, ge=0, le=10000)
    paper_fill_delay_ms_min: int = Field(default=100, ge=0, le=10000)
    paper_fill_delay_ms_max: int = Field(default=500, ge=0, le=10000)
    paper_modify_delay_ms_min: int = Field(default=150, ge=0, le=10000)
    paper_modify_delay_ms_max: int = Field(default=500, ge=0, le=10000)
    paper_cancel_delay_ms_min: int = Field(default=150, ge=0, le=10000)
    paper_cancel_delay_ms_max: int = Field(default=500, ge=0, le=10000)
    paper_results_save_folder: str = "reports/paper_trading"
    paper_save_csv_enabled: bool = True
    paper_save_excel_enabled: bool = True
    paper_save_json_audit_enabled: bool = True
    paper_replay_mode_enabled: bool = True
    paper_stress_test_mode_enabled: bool = False
    real_mode_unlock_requires_paper_readiness: bool = False
    minimum_paper_sessions_for_real_warning: int = Field(default=3, ge=1, le=100)
    allow_paper_trade_with_stale_data: bool = False
    allow_paper_trade_without_depth: bool = True
    allow_paper_trade_without_charges: bool = False
    allow_paper_trade_without_protective_sl: bool = False
    allow_negative_paper_balance: bool = False
    allow_unlimited_paper_margin: bool = False
    allow_reset_with_active_paper_trade: bool = False
    allow_optimistic_fill_for_real_readiness: bool = False

    backtesting_enabled: bool = True
    backtest_initial_balance: float = Field(default=100000, gt=0)
    backtest_default_lots: int = Field(default=1, ge=1, le=100)
    backtest_default_fill_model: str = "REALISTIC"
    backtest_charges_enabled: bool = True
    backtest_net_pnl_required: bool = True
    backtest_save_reports_enabled: bool = True
    backtest_require_schema_validation: bool = True
    block_backtest_on_critical_schema_error: bool = True
    allow_nearest_previous_context_candle: bool = True
    allow_unknown_file_type: bool = False
    block_backtest_on_critical_lookahead: bool = True
    invalidate_sample_on_minor_lookahead: bool = True
    allow_same_candle_entry_exit: bool = False
    same_candle_rule: str = "CONSERVATIVE_ADVERSE_FIRST"
    intrabar_assumption: str = "CONSERVATIVE"
    backtest_partial_fill_enabled: bool = True
    backtest_sl_limit_miss_enabled: bool = True
    backtest_slippage_enabled: bool = True
    backtest_ltp_fallback_enabled: bool = True
    backtest_ltp_fallback_reduces_reliability: bool = True
    backtest_optimistic_fills_allowed: bool = False
    backtest_conservative_mode_default: bool = True
    allow_backtest_lot_size_assumption: bool = True
    default_backtest_lot_size: int = Field(default=75, ge=1)
    allow_backtest_tick_size_assumption: bool = True
    default_backtest_tick_size: float = Field(default=0.05, gt=0)
    warn_if_historical_contract_metadata_missing: bool = True
    backtest_charges_model: str = "ZERODHA_LIKE_ESTIMATE"
    backtest_show_charges_impact: bool = True
    backtest_results_save_folder: str = "reports/backtesting"
    backtest_save_csv_enabled: bool = True
    backtest_save_excel_enabled: bool = True
    backtest_save_json_audit_enabled: bool = True
    backtest_include_invalid_samples_in_reports: bool = True
    backtest_default_metrics_valid_samples_only: bool = True
    allow_lookahead_for_debug: bool = False
    allow_optimistic_same_candle_resolution: bool = False
    allow_future_indicator_columns: bool = False
    allow_execution_forward_fill: bool = False
    allow_perfect_fills: bool = False
    hide_backtest_assumptions: bool = False
    hide_invalid_samples: bool = False
    disable_charges: bool = False

    market_behaviour_enabled: bool = True
    market_behaviour_source_mode: str = "AUTO"
    ready_confidence_threshold: int = Field(default=75, ge=0, le=100)
    watch_confidence_threshold: int = Field(default=60, ge=0, le=100)
    no_trade_confidence_threshold: int = Field(default=40, ge=0, le=100)
    require_playbook_for_ready: bool = True
    require_data_quality_for_ready: bool = True
    require_closed_candle_confirmation: bool = True
    prefer_nifty_futures_for_primary_direction: bool = True
    opening_range_minutes: int = Field(default=15, ge=5, le=60)
    block_ready_before_opening_range_complete: bool = True
    allow_opening_momentum_playbook: bool = False
    opening_volatility_confidence_cap: int = Field(default=60, ge=0, le=100)
    closing_volatility_confidence_cap: int = Field(default=60, ge=0, le=100)
    bias_lock_enabled: bool = True
    bias_decay_enabled: bool = True
    watch_bias_max_minutes: int = Field(default=20, ge=1, le=240)
    ready_signal_max_minutes: int = Field(default=5, ge=1, le=60)
    require_bias_confirmation_for_ready: bool = True
    breadth_enabled: bool = True
    breadth_required_for_a_grade: bool = True
    sector_leadership_enabled: bool = True
    banknifty_confirmation_weight: float = Field(default=0.15, ge=0, le=1)
    weak_breadth_confidence_cap: int = Field(default=70, ge=0, le=100)
    sector_conflict_confidence_cap: int = Field(default=70, ge=0, le=100)
    event_risk_filter_enabled: bool = True
    manual_event_risk_level: str = "NONE"
    block_ready_on_high_event_risk: bool = True
    block_all_on_extreme_event_risk: bool = True
    expiry_theta_filter_enabled: bool = True
    expiry_day_confidence_cap: int = Field(default=75, ge=0, le=100)
    late_expiry_day_confidence_cap: int = Field(default=60, ge=0, le=100)
    trap_detection_enabled: bool = True
    high_trap_risk_blocks_ready: bool = True
    extreme_trap_risk_blocks_all: bool = True
    no_chase_enabled: bool = True
    require_retest_after_extended_breakout: bool = True
    max_impulse_candles_without_pullback: int = Field(default=3, ge=2, le=20)
    minimum_market_data_quality_for_watch: int = Field(default=70, ge=0, le=100)
    minimum_market_data_quality_for_ready: int = Field(default=85, ge=0, le=100)
    block_ready_on_stale_data: bool = True
    block_all_on_critical_backlog: bool = True
    cap_confidence_on_low_candle_quality: bool = True
    market_behaviour_backtest_enabled: bool = True
    market_behaviour_backtest_no_lookahead_required: bool = True
    cap_confidence_on_low_backtest_reliability: bool = True
    disable_market_data_gate: bool = False
    disable_trap_detection: bool = False
    disable_no_chase: bool = False
    disable_event_risk_filter: bool = False
    allow_ready_without_playbook: bool = False
    allow_ready_with_stale_data: bool = False
    allow_ready_during_market_closed: bool = False
    allow_bias_flip_without_confirmation: bool = False
    allow_opening_ready_without_confirmation: bool = False
    allow_replay_as_live: bool = False

    trade_strategy_enabled: bool = True
    selected_trade_mode: str = "SCALPING"
    selected_lots: int = Field(default=1, ge=1, le=100)
    require_trade_thesis: bool = True
    require_module1_ready_for_entry: bool = True
    require_selected_contract_validation: bool = True
    require_data_quality_for_entry: bool = True
    allow_watch_to_prepare_but_not_enter: bool = True
    ready_required_for_entry: bool = True
    entry_readiness_threshold: str = "READY"
    default_entry_urgency: str = "NORMAL"
    allow_immediate_entry_urgency: bool = False
    max_entry_signal_age_seconds: int = Field(default=180, ge=5, le=3600)
    entry_zone_tolerance_ticks: int = Field(default=4, ge=1, le=100)
    block_unsuitable_mode: bool = True
    allow_weak_mode_in_paper: bool = True
    allow_weak_mode_in_real: bool = False
    minimum_trade_grade_paper: str = "B"
    minimum_trade_grade_backtest: str = "B"
    minimum_trade_grade_real: str = "A"
    allow_b_grade_scalps: bool = False
    allow_b_grade_trend_ride: bool = False
    block_c_grade_trades: bool = True
    initial_sl_required: bool = True
    sl_breathing_room_required: bool = True
    block_trade_if_sl_invalid: bool = True
    minimum_sl_distance_ticks: int = Field(default=8, ge=2, le=500)
    sl_limit_buffer_ticks: int = Field(default=2, ge=1, le=100)
    do_not_tighten_too_early_enabled: bool = True
    breakeven_minimum_R: float = Field(default=1.2, ge=0.5, le=5)
    target_plan_required: bool = True
    minimum_reward_risk_scalping: float = Field(default=1.2, ge=0.5, le=10)
    minimum_reward_risk_trend_ride: float = Field(default=1.6, ge=0.5, le=10)
    target_extension_enabled: bool = True
    time_stop_enabled: bool = True
    scalping_time_stop_seconds_min: int = Field(default=60, ge=15, le=600)
    scalping_time_stop_seconds_max: int = Field(default=120, ge=30, le=1200)
    trend_ride_time_stop_candles_min: int = Field(default=2, ge=1, le=20)
    trend_ride_time_stop_candles_max: int = Field(default=4, ge=2, le=40)
    allow_time_stop_extension_once: bool = True
    premium_response_required: bool = True
    premium_stall_max_count: int = Field(default=2, ge=1, le=20)
    premium_failure_hard_exit_enabled: bool = True
    opposite_premium_warning_enabled: bool = True
    exit_hierarchy_enabled: bool = True
    hard_exit_overrides_target: bool = True
    data_unsafe_exit_enabled: bool = True
    market_behaviour_reversal_exit_enabled: bool = True
    end_of_day_strategy_exit_enabled: bool = True
    adaptive_sl_phase_enabled: bool = True
    max_order_modification_awareness_enabled: bool = True
    modification_warning_threshold: int = Field(default=8, ge=1, le=24)
    modification_hard_limit: int = Field(default=10, ge=2, le=25)
    partial_exit_enabled: bool = False
    minimum_lots_for_partial_exit: int = Field(default=2, ge=2, le=100)
    partial_exit_fraction: float = Field(default=0.5, gt=0, lt=1)
    partial_exit_after_R: float = Field(default=1.5, ge=0.5, le=10)
    expiry_holding_adjustment_enabled: bool = True
    spread_exit_risk_enabled: bool = True
    block_entry_on_dangerous_spread: bool = True
    spread_warning_percent: float = Field(default=1.5, ge=0.1, le=20)
    spread_danger_percent: float = Field(default=3.0, ge=0.2, le=50)
    reentry_enabled: bool = True
    reentry_requires_fresh_setup: bool = True
    cooldown_after_loss_minutes: int = Field(default=10, ge=0, le=240)
    daily_loss_lock_enabled: bool = True
    daily_loss_lock_amount: float = Field(default=3000, gt=0)
    profit_protection_amount: float = Field(default=5000, gt=0)
    overtrading_guard_enabled: bool = True
    max_trades_before_overtrading_guard: int = Field(default=6, ge=1, le=100)
    trade_strategy_backtest_enabled: bool = True
    store_module2_output_in_backtest: bool = True
    paper_consumes_trade_strategy_output: bool = True
    allow_entry_without_trade_thesis: bool = False
    allow_entry_when_module1_watch_only: bool = False
    allow_entry_when_module1_no_trade: bool = False
    allow_entry_with_unsuitable_mode: bool = False
    allow_entry_with_invalid_sl: bool = False
    allow_entry_with_stale_data: bool = False
    allow_entry_with_dangerous_spread: bool = False
    disable_premium_response_exit: bool = False
    disable_time_stop: bool = False
    disable_exit_hierarchy: bool = False
    disable_do_not_tighten_guard: bool = False
    allow_real_mode_b_grade_trade: bool = False
    allow_strategy_to_place_orders_directly: bool = False

    # Phase 9 broker execution safety contract.
    broker_execution_enabled: bool = True
    broker_execution_mode: str = "DRY_RUN"
    real_order_execution_enabled: bool = False
    real_order_placement_locked: bool = True
    fake_broker_enabled_in_development: bool = True
    dry_run_order_validation_enabled: bool = True
    require_module2_instruction_for_order: bool = True
    require_pre_order_checklist: bool = True
    require_broker_session_for_real_order: bool = True
    require_instrument_master_for_order: bool = True
    require_selected_contract_match: bool = True
    require_lot_size_validation: bool = True
    require_tick_size_validation: bool = True
    require_market_data_freshness_for_order: bool = True
    require_depth_for_real_orders: bool = True
    allow_entry_without_depth_in_dry_run: bool = True
    broker_spread_warning_percent: float = Field(default=1.5, ge=0.1, le=20)
    broker_spread_danger_percent: float = Field(default=3.0, ge=0.2, le=50)
    duplicate_order_guard_enabled: bool = True
    one_active_trade_execution_rule: bool = True
    broker_order_tag_prefix: str = Field(default="TP", min_length=1, max_length=8)
    broker_modification_warning_threshold: int = Field(default=8, ge=1, le=24)
    broker_modification_hard_limit: int = Field(default=10, ge=2, le=25)
    protective_sl_required_after_fill: bool = True
    protective_sl_failure_locks_trading: bool = True
    partial_fill_protection_required: bool = True
    reconciliation_required_on_startup: bool = True
    manual_intervention_blocks_new_orders: bool = True
    crash_recovery_blocks_until_resolved: bool = True
    kill_switch_enabled: bool = True
    kill_switch_blocks_new_orders: bool = True
    allow_real_market_order: bool = False
    allow_real_sl_m_order: bool = False
    allow_real_mis_order: bool = False
    allow_real_cover_order: bool = False
    allow_real_bracket_order: bool = False
    allow_real_amo_order: bool = False
    allow_real_iceberg_order: bool = False
    allow_real_basket_order: bool = False
    allow_real_order_without_margin_check: bool = False
    allow_real_order_without_fresh_data: bool = False
    allow_real_order_without_depth: bool = False
    allow_real_order_without_protective_sl_plan: bool = False
    allow_duplicate_order: bool = False
    allow_second_active_trade: bool = False
    allow_unvalidated_contract: bool = False
    allow_unknown_lot_size: bool = False
    allow_unknown_tick_size: bool = False

    # Phase 12 controlled real-mode safety unlock. These settings define policy only;
    # they never directly unlock real order placement.
    real_controlled_1_lot_policy_enabled: bool = True
    real_mode_unlock_requires_daily_confirmation: bool = True
    real_mode_unlock_expires_on_restart: bool = True
    real_mode_unlock_expires_on_logout: bool = True
    real_mode_unlock_expires_on_market_close: bool = True
    real_gate_token_ttl_seconds: int = Field(default=15, ge=5, le=60)
    max_lots_per_real_trade: int = Field(default=1, ge=1, le=1)
    max_active_real_trades: int = Field(default=1, ge=1, le=1)
    real_daily_max_trades: int = Field(default=1, ge=1, le=5)
    real_cooldown_after_trade_minutes: int = Field(default=10, ge=0, le=240)
    real_entry_order_type: str = "LIMIT"
    real_protective_sl_order_type: str = "SL"
    real_exit_order_type: str = "LIMIT"
    real_product: str = "NRML"
    real_variety: str = "regular"
    real_exchange: str = "NFO"
    real_no_overnight_hold: bool = True
    real_square_off_time: str = "15:15"
    real_daily_loss_limit_enabled: bool = True
    real_reconciliation_required_before_entry: bool = True
    real_incident_lock_enabled: bool = True
    allow_real_more_than_one_lot: bool = False
    allow_real_multiple_active_trades: bool = False
    allow_real_market_orders: bool = False
    allow_real_sl_m_orders: bool = False
    allow_real_mis: bool = False
    allow_real_co_bo: bool = False
    allow_real_random_contract: bool = False
    allow_real_persistent_unlock: bool = False
    allow_real_frontend_order_logic: bool = False

    # Phase 13 live-operations hardening. These settings add monitors and runbooks only;
    # they do not expand real trading permissions.
    live_ops_enabled: bool = True
    day_start_checklist_required: bool = True
    pre_market_checklist_required: bool = True
    production_readiness_required_for_real_arm: bool = True
    safety_regression_required_for_real_arm: bool = True
    restart_recovery_required_on_startup: bool = True
    eod_reconciliation_required: bool = True
    broker_latency_monitor_enabled: bool = True
    rate_limit_monitor_enabled: bool = True
    websocket_health_monitor_enabled: bool = True
    order_update_health_monitor_enabled: bool = True
    system_health_monitor_enabled: bool = True
    clock_drift_monitor_enabled: bool = True
    network_health_monitor_enabled: bool = True
    heartbeat_monitor_enabled: bool = True
    broker_latency_degraded_ms: int = Field(default=500, ge=50, le=10000)
    broker_latency_high_risk_ms: int = Field(default=1500, ge=100, le=20000)
    order_update_stale_seconds: int = Field(default=15, ge=2, le=300)
    websocket_stale_seconds: int = Field(default=5, ge=1, le=120)
    rate_limit_caution_threshold: float = Field(default=0.6, ge=0.1, le=0.99)
    disk_free_space_warning_mb: int = Field(default=512, ge=64, le=1048576)
    block_new_entries_after_time: str = "15:20"
    eod_reconciliation_time: str = "15:25"
    no_overnight_hold_default: bool = True
    eod_report_auto_export_enabled: bool = True
    backup_enabled: bool = True
    backup_folder: str = "backups"
    backup_exclude_secrets: bool = True
    backup_before_real_arm: bool = True
    chaos_drills_enabled_in_development: bool = True
    chaos_drills_enabled_in_real: bool = False
    mock_live_day_enabled: bool = True
    safety_regression_suite_enabled: bool = True
    disable_live_ops_supervisor: bool = False
    disable_day_start_checklist: bool = False
    disable_pre_market_checklist: bool = False
    disable_restart_recovery_validation: bool = False
    disable_audit_integrity_check: bool = False
    disable_eod_reconciliation: bool = False
    ignore_broker_latency_for_real: bool = False
    ignore_rate_limits_for_real: bool = False
    ignore_clock_drift_for_real: bool = False
    ignore_websocket_health_for_real: bool = False
    allow_real_expansion_phase13: bool = False

    @model_validator(mode="after")
    def enforce_phase_safety(self) -> Settings:
        """Reject any configuration that attempts to bypass Phase 9 safety."""
        unsafe_enabled = {
            "real_trading_enabled": self.real_trading_enabled,
            "paper_trading_enabled": self.paper_trading_enabled,
            "backtest_enabled": self.backtest_enabled,
            "allow_market_orders": self.allow_market_orders,
            "allow_sl_m_orders": self.allow_sl_m_orders,
            "allow_mis_orders": self.allow_mis_orders,
            "allow_cover_orders": self.allow_cover_orders,
            "allow_bracket_orders": self.allow_bracket_orders,
            "allow_multiple_active_trades": self.allow_multiple_active_trades,
            "disable_protective_sl": self.disable_protective_sl,
            "disable_schema_validation": self.disable_schema_validation,
            "disable_dry_run_validation": self.disable_dry_run_validation,
            "use_uploaded_indicators": self.use_uploaded_indicators,
            "allow_forward_fill_execution_data": self.allow_forward_fill_execution_data,
            "auto_open_login_browser": self.auto_open_login_browser,
            "allow_user_override_static_ip_warning": (self.allow_user_override_static_ip_warning),
            "websocket_auto_connect_after_login": self.websocket_auto_connect_after_login,
            "websocket_auto_reconnect_enabled": self.websocket_auto_reconnect_enabled,
            "store_secrets_unencrypted": self.store_secrets_unencrypted,
            "expose_access_token_to_frontend": self.expose_access_token_to_frontend,
            "expose_api_secret_to_frontend": self.expose_api_secret_to_frontend,
            "replay_mode_enabled_in_real": self.replay_mode_enabled_in_real,
            "disable_data_freshness_checks": self.disable_data_freshness_checks,
            "disable_backlog_blocking": self.disable_backlog_blocking,
            "disable_clock_drift_block": self.disable_clock_drift_block,
            "allow_unbounded_tick_queue": self.allow_unbounded_tick_queue,
            "allow_live_trading_with_stale_data": self.allow_live_trading_with_stale_data,
            "allow_real_mode_replay_ticks": self.allow_real_mode_replay_ticks,
            "paper_ltp_fallback_allowed_for_real_readiness": (
                self.paper_ltp_fallback_allowed_for_real_readiness
            ),
            "real_mode_unlock_requires_paper_readiness": (
                self.real_mode_unlock_requires_paper_readiness
            ),
            "allow_paper_trade_with_stale_data": self.allow_paper_trade_with_stale_data,
            "allow_paper_trade_without_charges": self.allow_paper_trade_without_charges,
            "allow_paper_trade_without_protective_sl": (
                self.allow_paper_trade_without_protective_sl
            ),
            "allow_negative_paper_balance": self.allow_negative_paper_balance,
            "allow_unlimited_paper_margin": self.allow_unlimited_paper_margin,
            "allow_reset_with_active_paper_trade": self.allow_reset_with_active_paper_trade,
            "allow_optimistic_fill_for_real_readiness": (
                self.allow_optimistic_fill_for_real_readiness
            ),
            "backtest_optimistic_fills_allowed": self.backtest_optimistic_fills_allowed,
            "allow_lookahead_for_debug": self.allow_lookahead_for_debug,
            "allow_optimistic_same_candle_resolution": (
                self.allow_optimistic_same_candle_resolution
            ),
            "allow_future_indicator_columns": self.allow_future_indicator_columns,
            "allow_execution_forward_fill": self.allow_execution_forward_fill,
            "allow_perfect_fills": self.allow_perfect_fills,
            "hide_backtest_assumptions": self.hide_backtest_assumptions,
            "hide_invalid_samples": self.hide_invalid_samples,
            "disable_charges": self.disable_charges,
            "allow_opening_momentum_playbook": self.allow_opening_momentum_playbook,
            "disable_market_data_gate": self.disable_market_data_gate,
            "disable_trap_detection": self.disable_trap_detection,
            "disable_no_chase": self.disable_no_chase,
            "disable_event_risk_filter": self.disable_event_risk_filter,
            "allow_ready_without_playbook": self.allow_ready_without_playbook,
            "allow_ready_with_stale_data": self.allow_ready_with_stale_data,
            "allow_ready_during_market_closed": self.allow_ready_during_market_closed,
            "allow_bias_flip_without_confirmation": (self.allow_bias_flip_without_confirmation),
            "allow_opening_ready_without_confirmation": (
                self.allow_opening_ready_without_confirmation
            ),
            "allow_replay_as_live": self.allow_replay_as_live,
            "allow_weak_mode_in_real": self.allow_weak_mode_in_real,
            "allow_entry_without_trade_thesis": self.allow_entry_without_trade_thesis,
            "allow_entry_when_module1_watch_only": (self.allow_entry_when_module1_watch_only),
            "allow_entry_when_module1_no_trade": self.allow_entry_when_module1_no_trade,
            "allow_entry_with_unsuitable_mode": self.allow_entry_with_unsuitable_mode,
            "allow_entry_with_invalid_sl": self.allow_entry_with_invalid_sl,
            "allow_entry_with_stale_data": self.allow_entry_with_stale_data,
            "allow_entry_with_dangerous_spread": (self.allow_entry_with_dangerous_spread),
            "disable_premium_response_exit": self.disable_premium_response_exit,
            "disable_time_stop": self.disable_time_stop,
            "disable_exit_hierarchy": self.disable_exit_hierarchy,
            "disable_do_not_tighten_guard": self.disable_do_not_tighten_guard,
            "allow_real_mode_b_grade_trade": self.allow_real_mode_b_grade_trade,
            "allow_strategy_to_place_orders_directly": (
                self.allow_strategy_to_place_orders_directly
            ),
            "real_order_execution_enabled": self.real_order_execution_enabled,
            "allow_real_market_order": self.allow_real_market_order,
            "allow_real_sl_m_order": self.allow_real_sl_m_order,
            "allow_real_mis_order": self.allow_real_mis_order,
            "allow_real_cover_order": self.allow_real_cover_order,
            "allow_real_bracket_order": self.allow_real_bracket_order,
            "allow_real_amo_order": self.allow_real_amo_order,
            "allow_real_iceberg_order": self.allow_real_iceberg_order,
            "allow_real_basket_order": self.allow_real_basket_order,
            "allow_real_order_without_margin_check": (self.allow_real_order_without_margin_check),
            "allow_real_order_without_fresh_data": (self.allow_real_order_without_fresh_data),
            "allow_real_order_without_depth": self.allow_real_order_without_depth,
            "allow_real_order_without_protective_sl_plan": (
                self.allow_real_order_without_protective_sl_plan
            ),
            "allow_duplicate_order": self.allow_duplicate_order,
            "allow_second_active_trade": self.allow_second_active_trade,
            "allow_unvalidated_contract": self.allow_unvalidated_contract,
            "allow_unknown_lot_size": self.allow_unknown_lot_size,
            "allow_unknown_tick_size": self.allow_unknown_tick_size,
            "allow_real_more_than_one_lot": self.allow_real_more_than_one_lot,
            "allow_real_multiple_active_trades": self.allow_real_multiple_active_trades,
            "allow_real_market_orders": self.allow_real_market_orders,
            "allow_real_sl_m_orders": self.allow_real_sl_m_orders,
            "allow_real_mis": self.allow_real_mis,
            "allow_real_co_bo": self.allow_real_co_bo,
            "allow_real_random_contract": self.allow_real_random_contract,
            "allow_real_persistent_unlock": self.allow_real_persistent_unlock,
            "allow_real_frontend_order_logic": self.allow_real_frontend_order_logic,
            "chaos_drills_enabled_in_real": self.chaos_drills_enabled_in_real,
            "disable_live_ops_supervisor": self.disable_live_ops_supervisor,
            "disable_day_start_checklist": self.disable_day_start_checklist,
            "disable_pre_market_checklist": self.disable_pre_market_checklist,
            "disable_restart_recovery_validation": self.disable_restart_recovery_validation,
            "disable_audit_integrity_check": self.disable_audit_integrity_check,
            "disable_eod_reconciliation": self.disable_eod_reconciliation,
            "ignore_broker_latency_for_real": self.ignore_broker_latency_for_real,
            "ignore_rate_limits_for_real": self.ignore_rate_limits_for_real,
            "ignore_clock_drift_for_real": self.ignore_clock_drift_for_real,
            "ignore_websocket_health_for_real": self.ignore_websocket_health_for_real,
            "allow_real_expansion_phase13": self.allow_real_expansion_phase13,
        }
        requested_unsafe = [name for name, enabled in unsafe_enabled.items() if enabled]
        if requested_unsafe:
            raise ValueError(
                "Phase 6 safety lock retained through Phase 7 rejects enabled settings: "
                + ", ".join(requested_unsafe)
            )

        required_guards = {
            "dry_run_enabled": self.dry_run_enabled,
            "single_local_server_enabled": self.single_local_server_enabled,
            "single_instance_lock_enabled": self.single_instance_lock_enabled,
            "canonical_schema_required": self.canonical_schema_required,
            "dangerous_settings_hidden_by_default": self.dangerous_settings_hidden_by_default,
            "schema_validation_required": self.schema_validation_required,
            "global_canonical_schema_enabled": self.global_canonical_schema_enabled,
            "block_real_trading_on_schema_mismatch": (self.block_real_trading_on_schema_mismatch),
            "block_paper_trading_on_critical_schema_mismatch": (
                self.block_paper_trading_on_critical_schema_mismatch
            ),
            "block_backtest_on_missing_required_fields": (
                self.block_backtest_on_missing_required_fields
            ),
            "require_user_confirmation_for_medium_mapping": (
                self.require_user_confirmation_for_medium_mapping
            ),
            "require_user_confirmation_for_indicator_columns": (
                self.require_user_confirmation_for_indicator_columns
            ),
            "recalculate_indicators_internally": self.recalculate_indicators_internally,
            "allow_timezone_assumption_for_indian_market": (
                self.allow_timezone_assumption_for_indian_market
            ),
            "block_trade_if_execution_candle_missing": (
                self.block_trade_if_execution_candle_missing
            ),
            "manual_login_url_copy_fallback": self.manual_login_url_copy_fallback,
            "validate_session_on_startup": self.validate_session_on_startup,
            "validate_session_before_real_order": self.validate_session_before_real_order,
            "require_static_ip_for_real_orders": self.require_static_ip_for_real_orders,
            "mask_secrets_in_ui": self.mask_secrets_in_ui,
            "mask_secrets_in_logs": self.mask_secrets_in_logs,
            "encrypt_api_credentials": self.encrypt_api_credentials,
            "websocket_primary_enabled": self.websocket_primary_enabled,
            "drop_old_noncritical_ticks_on_backlog": (self.drop_old_noncritical_ticks_on_backlog),
            "coalesce_ticks_by_instrument": self.coalesce_ticks_by_instrument,
            "block_new_entries_on_serious_backlog": (self.block_new_entries_on_serious_backlog),
            "reconnect_enabled": self.reconnect_enabled,
            "quote_snapshot_after_reconnect": self.quote_snapshot_after_reconnect,
            "replay_mode_enabled_in_development": (self.replay_mode_enabled_in_development),
            "market_behaviour_enabled": self.market_behaviour_enabled,
            "require_playbook_for_ready": self.require_playbook_for_ready,
            "require_data_quality_for_ready": self.require_data_quality_for_ready,
            "require_closed_candle_confirmation": (self.require_closed_candle_confirmation),
            "prefer_nifty_futures_for_primary_direction": (
                self.prefer_nifty_futures_for_primary_direction
            ),
            "block_ready_before_opening_range_complete": (
                self.block_ready_before_opening_range_complete
            ),
            "bias_lock_enabled": self.bias_lock_enabled,
            "bias_decay_enabled": self.bias_decay_enabled,
            "require_bias_confirmation_for_ready": (self.require_bias_confirmation_for_ready),
            "breadth_enabled": self.breadth_enabled,
            "breadth_required_for_a_grade": self.breadth_required_for_a_grade,
            "sector_leadership_enabled": self.sector_leadership_enabled,
            "event_risk_filter_enabled": self.event_risk_filter_enabled,
            "block_ready_on_high_event_risk": self.block_ready_on_high_event_risk,
            "block_all_on_extreme_event_risk": (self.block_all_on_extreme_event_risk),
            "expiry_theta_filter_enabled": self.expiry_theta_filter_enabled,
            "trap_detection_enabled": self.trap_detection_enabled,
            "high_trap_risk_blocks_ready": self.high_trap_risk_blocks_ready,
            "extreme_trap_risk_blocks_all": self.extreme_trap_risk_blocks_all,
            "no_chase_enabled": self.no_chase_enabled,
            "require_retest_after_extended_breakout": (self.require_retest_after_extended_breakout),
            "block_ready_on_stale_data": self.block_ready_on_stale_data,
            "block_all_on_critical_backlog": self.block_all_on_critical_backlog,
            "cap_confidence_on_low_candle_quality": (self.cap_confidence_on_low_candle_quality),
            "market_behaviour_backtest_enabled": (self.market_behaviour_backtest_enabled),
            "market_behaviour_backtest_no_lookahead_required": (
                self.market_behaviour_backtest_no_lookahead_required
            ),
            "cap_confidence_on_low_backtest_reliability": (
                self.cap_confidence_on_low_backtest_reliability
            ),
            "trade_strategy_enabled": self.trade_strategy_enabled,
            "require_trade_thesis": self.require_trade_thesis,
            "require_module1_ready_for_entry": self.require_module1_ready_for_entry,
            "require_selected_contract_validation": (self.require_selected_contract_validation),
            "require_data_quality_for_entry": self.require_data_quality_for_entry,
            "allow_watch_to_prepare_but_not_enter": (self.allow_watch_to_prepare_but_not_enter),
            "ready_required_for_entry": self.ready_required_for_entry,
            "block_unsuitable_mode": self.block_unsuitable_mode,
            "block_c_grade_trades": self.block_c_grade_trades,
            "initial_sl_required": self.initial_sl_required,
            "sl_breathing_room_required": self.sl_breathing_room_required,
            "block_trade_if_sl_invalid": self.block_trade_if_sl_invalid,
            "do_not_tighten_too_early_enabled": (self.do_not_tighten_too_early_enabled),
            "target_plan_required": self.target_plan_required,
            "target_extension_enabled": self.target_extension_enabled,
            "time_stop_enabled": self.time_stop_enabled,
            "allow_time_stop_extension_once": self.allow_time_stop_extension_once,
            "premium_response_required": self.premium_response_required,
            "premium_failure_hard_exit_enabled": (self.premium_failure_hard_exit_enabled),
            "opposite_premium_warning_enabled": (self.opposite_premium_warning_enabled),
            "exit_hierarchy_enabled": self.exit_hierarchy_enabled,
            "hard_exit_overrides_target": self.hard_exit_overrides_target,
            "data_unsafe_exit_enabled": self.data_unsafe_exit_enabled,
            "market_behaviour_reversal_exit_enabled": (self.market_behaviour_reversal_exit_enabled),
            "end_of_day_strategy_exit_enabled": (self.end_of_day_strategy_exit_enabled),
            "adaptive_sl_phase_enabled": self.adaptive_sl_phase_enabled,
            "max_order_modification_awareness_enabled": (
                self.max_order_modification_awareness_enabled
            ),
            "expiry_holding_adjustment_enabled": (self.expiry_holding_adjustment_enabled),
            "spread_exit_risk_enabled": self.spread_exit_risk_enabled,
            "block_entry_on_dangerous_spread": (self.block_entry_on_dangerous_spread),
            "reentry_enabled": self.reentry_enabled,
            "reentry_requires_fresh_setup": self.reentry_requires_fresh_setup,
            "daily_loss_lock_enabled": self.daily_loss_lock_enabled,
            "overtrading_guard_enabled": self.overtrading_guard_enabled,
            "trade_strategy_backtest_enabled": self.trade_strategy_backtest_enabled,
            "store_module2_output_in_backtest": self.store_module2_output_in_backtest,
            "paper_consumes_trade_strategy_output": (self.paper_consumes_trade_strategy_output),
            "broker_execution_enabled": self.broker_execution_enabled,
            "real_order_placement_locked": self.real_order_placement_locked,
            "fake_broker_enabled_in_development": self.fake_broker_enabled_in_development,
            "dry_run_order_validation_enabled": self.dry_run_order_validation_enabled,
            "require_module2_instruction_for_order": (self.require_module2_instruction_for_order),
            "require_pre_order_checklist": self.require_pre_order_checklist,
            "require_broker_session_for_real_order": (self.require_broker_session_for_real_order),
            "require_instrument_master_for_order": (self.require_instrument_master_for_order),
            "require_selected_contract_match": self.require_selected_contract_match,
            "require_lot_size_validation": self.require_lot_size_validation,
            "require_tick_size_validation": self.require_tick_size_validation,
            "require_market_data_freshness_for_order": (
                self.require_market_data_freshness_for_order
            ),
            "require_depth_for_real_orders": self.require_depth_for_real_orders,
            "duplicate_order_guard_enabled": self.duplicate_order_guard_enabled,
            "one_active_trade_execution_rule": self.one_active_trade_execution_rule,
            "protective_sl_required_after_fill": self.protective_sl_required_after_fill,
            "protective_sl_failure_locks_trading": (self.protective_sl_failure_locks_trading),
            "partial_fill_protection_required": self.partial_fill_protection_required,
            "reconciliation_required_on_startup": (self.reconciliation_required_on_startup),
            "manual_intervention_blocks_new_orders": (self.manual_intervention_blocks_new_orders),
            "crash_recovery_blocks_until_resolved": (self.crash_recovery_blocks_until_resolved),
            "kill_switch_enabled": self.kill_switch_enabled,
            "kill_switch_blocks_new_orders": self.kill_switch_blocks_new_orders,
            "real_controlled_1_lot_policy_enabled": (
                self.real_controlled_1_lot_policy_enabled
            ),
            "real_mode_unlock_requires_daily_confirmation": (
                self.real_mode_unlock_requires_daily_confirmation
            ),
            "real_mode_unlock_expires_on_restart": self.real_mode_unlock_expires_on_restart,
            "real_mode_unlock_expires_on_logout": self.real_mode_unlock_expires_on_logout,
            "real_mode_unlock_expires_on_market_close": (
                self.real_mode_unlock_expires_on_market_close
            ),
            "real_no_overnight_hold": self.real_no_overnight_hold,
            "real_daily_loss_limit_enabled": self.real_daily_loss_limit_enabled,
            "real_reconciliation_required_before_entry": (
                self.real_reconciliation_required_before_entry
            ),
            "real_incident_lock_enabled": self.real_incident_lock_enabled,
            "live_ops_enabled": self.live_ops_enabled,
            "day_start_checklist_required": self.day_start_checklist_required,
            "pre_market_checklist_required": self.pre_market_checklist_required,
            "production_readiness_required_for_real_arm": (
                self.production_readiness_required_for_real_arm
            ),
            "safety_regression_required_for_real_arm": (
                self.safety_regression_required_for_real_arm
            ),
            "restart_recovery_required_on_startup": self.restart_recovery_required_on_startup,
            "eod_reconciliation_required": self.eod_reconciliation_required,
            "broker_latency_monitor_enabled": self.broker_latency_monitor_enabled,
            "rate_limit_monitor_enabled": self.rate_limit_monitor_enabled,
            "websocket_health_monitor_enabled": self.websocket_health_monitor_enabled,
            "order_update_health_monitor_enabled": self.order_update_health_monitor_enabled,
            "system_health_monitor_enabled": self.system_health_monitor_enabled,
            "clock_drift_monitor_enabled": self.clock_drift_monitor_enabled,
            "network_health_monitor_enabled": self.network_health_monitor_enabled,
            "heartbeat_monitor_enabled": self.heartbeat_monitor_enabled,
            "no_overnight_hold_default": self.no_overnight_hold_default,
            "eod_report_auto_export_enabled": self.eod_report_auto_export_enabled,
            "backup_enabled": self.backup_enabled,
            "backup_exclude_secrets": self.backup_exclude_secrets,
            "backup_before_real_arm": self.backup_before_real_arm,
            "mock_live_day_enabled": self.mock_live_day_enabled,
            "safety_regression_suite_enabled": self.safety_regression_suite_enabled,
        }
        disabled_guards = [name for name, enabled in required_guards.items() if not enabled]
        if disabled_guards:
            raise ValueError(
                "Phase 6 safety lock retained through Phase 7 requires enabled settings: "
                + ", ".join(disabled_guards)
            )
        if self.local_server_host != "127.0.0.1":
            raise ValueError("Phase 7 server host must remain 127.0.0.1")
        if self.mapping_medium_confidence_threshold >= self.mapping_high_confidence_threshold:
            raise ValueError("Medium mapping threshold must be below high threshold")
        if self.default_market_timezone != "Asia/Kolkata":
            raise ValueError("Phase 7 market timezone must remain Asia/Kolkata")
        if self.market_behaviour_source_mode not in {
            "AUTO",
            "LIVE_ZERODHA",
            "FAKE_REPLAY",
            "BACKTEST",
            "MANUAL_TEST",
            "DISABLED",
        }:
            raise ValueError("Unsupported Market Behaviour source mode")
        if not (
            self.no_trade_confidence_threshold
            < self.watch_confidence_threshold
            < self.ready_confidence_threshold
        ):
            raise ValueError(
                "Market Behaviour confidence thresholds must increase from "
                "no-trade to watch to ready"
            )
        if self.minimum_market_data_quality_for_watch >= self.minimum_market_data_quality_for_ready:
            raise ValueError("Market Behaviour watch data threshold must be below ready threshold")
        if self.market_data_source_mode not in {
            "DISABLED",
            "LIVE_ZERODHA",
            "FAKE_REPLAY",
            "MANUAL_TEST",
        }:
            raise ValueError("Unsupported market data source mode")
        if self.broker_execution_mode not in {"DISABLED", "DRY_RUN", "FAKE_BROKER"}:
            raise ValueError("Phase 9 broker execution mode cannot enable real orders")
        if self.real_entry_order_type != "LIMIT":
            raise ValueError("Phase 12 real entry order type must remain LIMIT")
        if self.real_protective_sl_order_type != "SL":
            raise ValueError("Phase 12 protective stoploss order type must remain SL")
        if self.real_exit_order_type != "LIMIT":
            raise ValueError("Phase 12 real exit order type must remain LIMIT")
        if self.real_product != "NRML":
            raise ValueError("Phase 12 real product must remain NRML")
        if self.real_variety != "regular":
            raise ValueError("Phase 12 real variety must remain regular")
        if self.real_exchange != "NFO":
            raise ValueError("Phase 12 real exchange must remain NFO")
        if self.real_square_off_time != "15:15":
            raise ValueError("Phase 12 real square-off time must remain 15:15")
        if self.block_new_entries_after_time != "15:20":
            raise ValueError("Phase 13 must block new entries after 15:20")
        if self.eod_reconciliation_time != "15:25":
            raise ValueError("Phase 13 EOD reconciliation time must remain 15:25")
        if self.broker_latency_degraded_ms >= self.broker_latency_high_risk_ms:
            raise ValueError("Broker latency degraded threshold must be below high risk")
        if self.broker_spread_warning_percent >= self.broker_spread_danger_percent:
            raise ValueError("Broker spread warning threshold must be below danger threshold")
        if self.broker_modification_warning_threshold >= self.broker_modification_hard_limit:
            raise ValueError("Broker modification warning threshold must be below hard limit")
        if self.selected_trade_mode not in {"SCALPING", "TREND_RIDE"}:
            raise ValueError("Unsupported selected trade mode")
        if self.entry_readiness_threshold != "READY":
            raise ValueError("Phase 8 entry readiness threshold must remain READY")
        if self.default_entry_urgency not in {
            "WAIT",
            "PATIENT",
            "NORMAL",
            "FAST",
        }:
            raise ValueError("Unsupported default entry urgency")
        if self.spread_warning_percent >= self.spread_danger_percent:
            raise ValueError("Spread warning threshold must be below danger threshold")
        if self.scalping_time_stop_seconds_min > self.scalping_time_stop_seconds_max:
            raise ValueError("Scalping time-stop minimum cannot exceed maximum")
        if self.trend_ride_time_stop_candles_min > self.trend_ride_time_stop_candles_max:
            raise ValueError("Trend Ride time-stop minimum cannot exceed maximum")
        if self.modification_warning_threshold >= self.modification_hard_limit:
            raise ValueError("Modification warning threshold must be below hard limit")
        if any(
            mode not in {"ltp", "quote", "full"}
            for mode in (
                self.selected_option_mode,
                self.nifty_futures_mode,
                self.nifty_spot_mode,
                self.banknifty_mode,
            )
        ):
            raise ValueError("Unsupported WebSocket subscription mode")
        if self.paper_fill_model not in {"CONSERVATIVE", "REALISTIC", "OPTIMISTIC"}:
            raise ValueError("Unsupported paper fill model")
        if self.backtest_default_fill_model not in {
            "CONSERVATIVE",
            "REALISTIC",
            "OPTIMISTIC",
        }:
            raise ValueError("Unsupported backtest fill model")
        if self.same_candle_rule not in {
            "BLOCK_SAME_CANDLE_EXIT",
            "CONSERVATIVE_ADVERSE_FIRST",
            "ALLOW_WITH_TICK_DATA_ONLY",
            "OPTIMISTIC_FAVORABLE_FIRST",
        }:
            raise ValueError("Unsupported same-candle rule")
        latency_ranges = (
            (self.paper_order_ack_delay_ms_min, self.paper_order_ack_delay_ms_max),
            (self.paper_fill_delay_ms_min, self.paper_fill_delay_ms_max),
            (self.paper_modify_delay_ms_min, self.paper_modify_delay_ms_max),
            (self.paper_cancel_delay_ms_min, self.paper_cancel_delay_ms_max),
        )
        if any(low > high for low, high in latency_ranges):
            raise ValueError("Paper latency minimum cannot exceed maximum")
        return self

    @property
    def real_mode_locked(self) -> bool:
        """Phase 9 has no valid path to real execution."""
        return (
            not self.real_trading_enabled
            and not self.real_order_execution_enabled
            and self.real_order_placement_locked
        )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Load environment overrides without requiring a secrets file."""
    load_dotenv(override=False)
    return Settings(
        app_name=os.getenv("APP_NAME", "Tradeplus Pro"),
        environment=os.getenv("ENVIRONMENT", "development"),
        local_server_host=os.getenv("LOCAL_SERVER_HOST", "127.0.0.1"),
        local_server_port=int(os.getenv("LOCAL_SERVER_PORT", "8000")),
        kite_callback_path=os.getenv("KITE_CALLBACK_PATH", "/kite/callback"),
        real_trading_enabled=_env_bool("REAL_TRADING_ENABLED", False),
        paper_trading_enabled=_env_bool("PAPER_TRADING_ENABLED", False),
        backtest_enabled=_env_bool("BACKTEST_ENABLED", False),
        dry_run_enabled=_env_bool("DRY_RUN_ENABLED", True),
        allow_market_orders=_env_bool("ALLOW_MARKET_ORDERS", False),
        allow_sl_m_orders=_env_bool("ALLOW_SL_M_ORDERS", False),
        allow_mis_orders=_env_bool("ALLOW_MIS_ORDERS", False),
        allow_cover_orders=_env_bool("ALLOW_COVER_ORDERS", False),
        allow_bracket_orders=_env_bool("ALLOW_BRACKET_ORDERS", False),
        allow_multiple_active_trades=_env_bool("ALLOW_MULTIPLE_ACTIVE_TRADES", False),
        disable_protective_sl=_env_bool("DISABLE_PROTECTIVE_SL", False),
        disable_schema_validation=_env_bool("DISABLE_SCHEMA_VALIDATION", False),
        disable_dry_run_validation=_env_bool("DISABLE_DRY_RUN_VALIDATION", False),
        single_local_server_enabled=_env_bool("SINGLE_LOCAL_SERVER_ENABLED", True),
        single_instance_lock_enabled=_env_bool("SINGLE_INSTANCE_LOCK_ENABLED", True),
        canonical_schema_required=_env_bool("CANONICAL_SCHEMA_REQUIRED", True),
        dangerous_settings_hidden_by_default=_env_bool(
            "DANGEROUS_SETTINGS_HIDDEN_BY_DEFAULT", True
        ),
        schema_validation_required=_env_bool("SCHEMA_VALIDATION_REQUIRED", True),
        global_canonical_schema_enabled=_env_bool("GLOBAL_CANONICAL_SCHEMA_ENABLED", True),
        block_real_trading_on_schema_mismatch=_env_bool(
            "BLOCK_REAL_TRADING_ON_SCHEMA_MISMATCH", True
        ),
        block_paper_trading_on_critical_schema_mismatch=_env_bool(
            "BLOCK_PAPER_TRADING_ON_CRITICAL_SCHEMA_MISMATCH", True
        ),
        block_backtest_on_missing_required_fields=_env_bool(
            "BLOCK_BACKTEST_ON_MISSING_REQUIRED_FIELDS", True
        ),
        mapping_high_confidence_threshold=_env_int("MAPPING_HIGH_CONFIDENCE_THRESHOLD", 90),
        mapping_medium_confidence_threshold=_env_int("MAPPING_MEDIUM_CONFIDENCE_THRESHOLD", 70),
        require_user_confirmation_for_medium_mapping=_env_bool(
            "REQUIRE_USER_CONFIRMATION_FOR_MEDIUM_MAPPING", True
        ),
        require_user_confirmation_for_indicator_columns=_env_bool(
            "REQUIRE_USER_CONFIRMATION_FOR_INDICATOR_COLUMNS", True
        ),
        use_uploaded_indicators=_env_bool("USE_UPLOADED_INDICATORS", False),
        recalculate_indicators_internally=_env_bool("RECALCULATE_INDICATORS_INTERNALLY", True),
        allow_timezone_assumption_for_indian_market=_env_bool(
            "ALLOW_TIMEZONE_ASSUMPTION_FOR_INDIAN_MARKET", True
        ),
        default_market_timezone=os.getenv("DEFAULT_MARKET_TIMEZONE", "Asia/Kolkata"),
        allow_forward_fill_context_data=_env_bool("ALLOW_FORWARD_FILL_CONTEXT_DATA", True),
        allow_forward_fill_execution_data=_env_bool("ALLOW_FORWARD_FILL_EXECUTION_DATA", False),
        block_trade_if_execution_candle_missing=_env_bool(
            "BLOCK_TRADE_IF_EXECUTION_CANDLE_MISSING", True
        ),
        save_api_credentials=_env_bool("SAVE_API_CREDENTIALS", False),
        auto_open_login_browser=_env_bool("AUTO_OPEN_LOGIN_BROWSER", False),
        manual_login_url_copy_fallback=_env_bool("MANUAL_LOGIN_URL_COPY_FALLBACK", True),
        validate_session_on_startup=_env_bool("VALIDATE_SESSION_ON_STARTUP", True),
        validate_session_before_real_order=_env_bool("VALIDATE_SESSION_BEFORE_REAL_ORDER", True),
        require_static_ip_for_real_orders=_env_bool("REQUIRE_STATIC_IP_FOR_REAL_ORDERS", True),
        allow_user_override_static_ip_warning=_env_bool(
            "ALLOW_USER_OVERRIDE_STATIC_IP_WARNING", False
        ),
        static_ip_status_manual_confirmation=_env_bool(
            "STATIC_IP_STATUS_MANUAL_CONFIRMATION", False
        ),
        expected_static_ip=os.getenv("EXPECTED_STATIC_IP"),
        instrument_master_fetch_on_startup=_env_bool("INSTRUMENT_MASTER_FETCH_ON_STARTUP", False),
        instrument_master_cache_folder=os.getenv(
            "INSTRUMENT_MASTER_CACHE_FOLDER", "data/instruments"
        ),
        websocket_auto_connect_after_login=_env_bool("WEBSOCKET_AUTO_CONNECT_AFTER_LOGIN", False),
        websocket_auto_reconnect_enabled=_env_bool("WEBSOCKET_AUTO_RECONNECT_ENABLED", False),
        mask_secrets_in_ui=_env_bool("MASK_SECRETS_IN_UI", True),
        mask_secrets_in_logs=_env_bool("MASK_SECRETS_IN_LOGS", True),
        encrypt_api_credentials=_env_bool("ENCRYPT_API_CREDENTIALS", True),
        store_secrets_unencrypted=_env_bool("STORE_SECRETS_UNENCRYPTED", False),
        expose_access_token_to_frontend=_env_bool("EXPOSE_ACCESS_TOKEN_TO_FRONTEND", False),
        expose_api_secret_to_frontend=_env_bool("EXPOSE_API_SECRET_TO_FRONTEND", False),
        websocket_primary_enabled=_env_bool("WEBSOCKET_PRIMARY_ENABLED", True),
        market_data_source_mode=os.getenv("MARKET_DATA_SOURCE_MODE", "DISABLED"),
        selected_option_mode=os.getenv("SELECTED_OPTION_MODE", "full"),
        nifty_futures_mode=os.getenv("NIFTY_FUTURES_MODE", "quote"),
        nifty_spot_mode=os.getenv("NIFTY_SPOT_MODE", "quote"),
        banknifty_mode=os.getenv("BANKNIFTY_MODE", "quote"),
        max_websocket_callback_ms=_env_int("MAX_WEBSOCKET_CALLBACK_MS", 10),
        max_latest_store_update_ms=_env_int("MAX_LATEST_STORE_UPDATE_MS", 20),
        max_active_trade_check_ms=_env_int("MAX_ACTIVE_TRADE_CHECK_MS", 100),
        max_entry_trigger_check_ms=_env_int("MAX_ENTRY_TRIGGER_CHECK_MS", 200),
        max_candle_builder_lag_ms=_env_int("MAX_CANDLE_BUILDER_LAG_MS", 1000),
        ui_update_interval_ms=_env_int("UI_UPDATE_INTERVAL_MS", 500),
        critical_queue_max_size=_env_int("CRITICAL_QUEUE_MAX_SIZE", 1000),
        candle_queue_max_size=_env_int("CANDLE_QUEUE_MAX_SIZE", 5000),
        ui_queue_max_size=_env_int("UI_QUEUE_MAX_SIZE", 500),
        audit_queue_max_size=_env_int("AUDIT_QUEUE_MAX_SIZE", 5000),
        drop_old_noncritical_ticks_on_backlog=_env_bool(
            "DROP_OLD_NONCRITICAL_TICKS_ON_BACKLOG", True
        ),
        coalesce_ticks_by_instrument=_env_bool("COALESCE_TICKS_BY_INSTRUMENT", True),
        block_new_entries_on_serious_backlog=_env_bool(
            "BLOCK_NEW_ENTRIES_ON_SERIOUS_BACKLOG", True
        ),
        block_new_entries_on_data_quality_below=_env_int(
            "BLOCK_NEW_ENTRIES_ON_DATA_QUALITY_BELOW", 85
        ),
        block_new_entries_on_critical_quality_below=_env_int(
            "BLOCK_NEW_ENTRIES_ON_CRITICAL_QUALITY_BELOW", 70
        ),
        clock_drift_warning_seconds=_env_int("CLOCK_DRIFT_WARNING_SECONDS", 2),
        clock_drift_block_seconds=_env_int("CLOCK_DRIFT_BLOCK_SECONDS", 5),
        reconnect_enabled=_env_bool("RECONNECT_ENABLED", True),
        quote_snapshot_after_reconnect=_env_bool("QUOTE_SNAPSHOT_AFTER_RECONNECT", True),
        data_recorder_enabled=_env_bool("DATA_RECORDER_ENABLED", False),
        tick_memory_retention_minutes=_env_int("TICK_MEMORY_RETENTION_MINUTES", 60),
        candle_retention_count_per_instrument=_env_int(
            "CANDLE_RETENTION_COUNT_PER_INSTRUMENT", 500
        ),
        replay_mode_enabled_in_development=_env_bool("REPLAY_MODE_ENABLED_IN_DEVELOPMENT", True),
        replay_mode_enabled_in_real=_env_bool("REPLAY_MODE_ENABLED_IN_REAL", False),
        disable_data_freshness_checks=_env_bool("DISABLE_DATA_FRESHNESS_CHECKS", False),
        disable_backlog_blocking=_env_bool("DISABLE_BACKLOG_BLOCKING", False),
        disable_clock_drift_block=_env_bool("DISABLE_CLOCK_DRIFT_BLOCK", False),
        allow_unbounded_tick_queue=_env_bool("ALLOW_UNBOUNDED_TICK_QUEUE", False),
        allow_live_trading_with_stale_data=_env_bool("ALLOW_LIVE_TRADING_WITH_STALE_DATA", False),
        allow_real_mode_replay_ticks=_env_bool("ALLOW_REAL_MODE_REPLAY_TICKS", False),
    )
