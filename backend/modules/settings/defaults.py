"""Default metadata rules for the central settings registry."""

from __future__ import annotations

from typing import Any

from app.settings import Settings
from backend.core.enums import (
    AppMode,
    DangerLevel,
    ModuleOwner,
    SettingCategory,
    SettingLevel,
    SettingValueType,
)

PHASE_LOCKED_TRUE_KEYS = {
    "real_trading_enabled",
    "real_order_execution_enabled",
    "allow_market_orders",
    "allow_sl_m_orders",
    "allow_mis_orders",
    "allow_cover_orders",
    "allow_bracket_orders",
    "allow_multiple_active_trades",
    "disable_protective_sl",
    "disable_schema_validation",
    "disable_dry_run_validation",
    "store_secrets_unencrypted",
    "expose_access_token_to_frontend",
    "expose_api_secret_to_frontend",
    "replay_mode_enabled_in_real",
    "disable_data_freshness_checks",
    "disable_backlog_blocking",
    "disable_clock_drift_block",
    "allow_unbounded_tick_queue",
    "allow_live_trading_with_stale_data",
    "allow_real_mode_replay_ticks",
    "allow_replay_as_live",
    "allow_opening_momentum_playbook",
    "disable_market_data_gate",
    "disable_trap_detection",
    "disable_no_chase",
    "disable_event_risk_filter",
    "allow_ready_without_playbook",
    "allow_ready_with_stale_data",
    "allow_ready_during_market_closed",
    "allow_bias_flip_without_confirmation",
    "allow_opening_ready_without_confirmation",
    "allow_entry_without_trade_thesis",
    "allow_entry_when_module1_watch_only",
    "allow_entry_when_module1_no_trade",
    "allow_entry_with_unsuitable_mode",
    "allow_entry_with_invalid_sl",
    "allow_entry_with_stale_data",
    "allow_entry_with_dangerous_spread",
    "disable_premium_response_exit",
    "disable_time_stop",
    "disable_exit_hierarchy",
    "disable_do_not_tighten_guard",
    "allow_real_mode_b_grade_trade",
    "allow_strategy_to_place_orders_directly",
    "allow_real_market_order",
    "allow_real_sl_m_order",
    "allow_real_mis_order",
    "allow_real_cover_order",
    "allow_real_bracket_order",
    "allow_real_amo_order",
    "allow_real_iceberg_order",
    "allow_real_basket_order",
    "allow_real_order_without_margin_check",
    "allow_real_order_without_fresh_data",
    "allow_real_order_without_depth",
    "allow_real_order_without_protective_sl_plan",
    "allow_duplicate_order",
    "allow_second_active_trade",
    "allow_unvalidated_contract",
    "allow_unknown_lot_size",
    "allow_unknown_tick_size",
    "bypass_pre_order_checklist",
    "bypass_duplicate_guard",
    "bypass_reconciliation",
    "allow_real_orders_phase9",
    "allow_real_more_than_one_lot",
    "allow_real_multiple_active_trades",
    "allow_real_market_orders",
    "allow_real_sl_m_orders",
    "allow_real_mis",
    "allow_real_co_bo",
    "allow_real_random_contract",
    "allow_real_persistent_unlock",
    "allow_real_frontend_order_logic",
    "chaos_drills_enabled_in_real",
    "disable_live_ops_supervisor",
    "disable_day_start_checklist",
    "disable_pre_market_checklist",
    "disable_restart_recovery_validation",
    "disable_audit_integrity_check",
    "disable_eod_reconciliation",
    "ignore_broker_latency_for_real",
    "ignore_rate_limits_for_real",
    "ignore_clock_drift_for_real",
    "ignore_websocket_health_for_real",
    "allow_real_expansion_phase13",
}

PHASE_LOCKED_FALSE_KEYS = {
    "real_order_placement_locked",
    "dry_run_order_validation_enabled",
    "schema_validation_required",
    "global_canonical_schema_enabled",
    "canonical_schema_required",
    "require_pre_order_checklist",
    "duplicate_order_guard_enabled",
    "one_active_trade_execution_rule",
    "protective_sl_required_after_fill",
    "protective_sl_failure_locks_trading",
    "reconciliation_required_on_startup",
    "manual_intervention_blocks_new_orders",
    "crash_recovery_blocks_until_resolved",
    "kill_switch_enabled",
    "kill_switch_blocks_new_orders",
    "real_controlled_1_lot_policy_enabled",
    "real_mode_unlock_requires_daily_confirmation",
    "real_mode_unlock_expires_on_restart",
    "real_mode_unlock_expires_on_logout",
    "real_mode_unlock_expires_on_market_close",
    "real_no_overnight_hold",
    "real_daily_loss_limit_enabled",
    "real_reconciliation_required_before_entry",
    "real_incident_lock_enabled",
    "live_ops_enabled",
    "day_start_checklist_required",
    "pre_market_checklist_required",
    "production_readiness_required_for_real_arm",
    "safety_regression_required_for_real_arm",
    "restart_recovery_required_on_startup",
    "eod_reconciliation_required",
    "broker_latency_monitor_enabled",
    "rate_limit_monitor_enabled",
    "websocket_health_monitor_enabled",
    "order_update_health_monitor_enabled",
    "system_health_monitor_enabled",
    "clock_drift_monitor_enabled",
    "network_health_monitor_enabled",
    "heartbeat_monitor_enabled",
    "no_overnight_hold_default",
    "eod_report_auto_export_enabled",
    "backup_enabled",
    "backup_exclude_secrets",
    "backup_before_real_arm",
    "mock_live_day_enabled",
    "safety_regression_suite_enabled",
    "mask_secrets_in_ui",
    "mask_secrets_in_logs",
    "encrypt_api_credentials",
}

SECRET_KEYS = {
    "api_key",
    "api_secret",
    "access_token",
    "request_token",
    "enctoken",
    "public_token",
    "checksum",
}

CANONICAL_DUPLICATE_GROUPS = {
    "allow_market_orders": {
        "allow_market_order",
        "allow_market_orders",
        "market_orders_enabled",
    },
    "allow_sl_m_orders": {"allow_sl_m_order", "allow_sl_m_orders", "sl_m_orders_enabled"},
    "app_max_modifications_per_order": {
        "app_max_modifications_per_order",
        "broker_modification_hard_limit",
        "modification_hard_limit",
    },
    "real_order_execution_enabled": {
        "real_order_execution_enabled",
    },
}


def infer_value_type(value: Any, key: str) -> SettingValueType:
    if key in SECRET_KEYS:
        return SettingValueType.SECRET
    if isinstance(value, bool):
        return SettingValueType.BOOLEAN
    if isinstance(value, int) and not isinstance(value, bool):
        return SettingValueType.INTEGER
    if isinstance(value, float):
        return SettingValueType.FLOAT
    if isinstance(value, list):
        return SettingValueType.LIST
    if isinstance(value, dict):
        return SettingValueType.DICT
    if key.endswith("_folder") or key.endswith("_path"):
        return SettingValueType.PATH
    if key in allowed_values_for(key):
        return SettingValueType.ENUM
    return SettingValueType.STRING


def allowed_values_for(key: str) -> list[Any]:
    values: dict[str, list[Any]] = {
        "broker_execution_mode": ["DISABLED", "DRY_RUN", "FAKE_BROKER"],
        "selected_trade_mode": ["SCALPING", "TREND_RIDE"],
        "paper_fill_model": ["CONSERVATIVE", "REALISTIC", "OPTIMISTIC"],
        "backtest_default_fill_model": ["CONSERVATIVE", "REALISTIC", "OPTIMISTIC"],
        "same_candle_rule": [
            "BLOCK_SAME_CANDLE_EXIT",
            "CONSERVATIVE_ADVERSE_FIRST",
            "ALLOW_WITH_TICK_DATA_ONLY",
            "OPTIMISTIC_FAVORABLE_FIRST",
        ],
        "market_data_source_mode": ["DISABLED", "LIVE_ZERODHA", "FAKE_REPLAY", "MANUAL_TEST"],
        "market_behaviour_source_mode": [
            "AUTO",
            "LIVE_ZERODHA",
            "FAKE_REPLAY",
            "BACKTEST",
            "MANUAL_TEST",
            "DISABLED",
        ],
        "manual_event_risk_level": ["NONE", "LOW", "MEDIUM", "HIGH", "EXTREME"],
        "entry_readiness_threshold": ["READY"],
        "default_entry_urgency": ["WAIT", "PATIENT", "NORMAL", "FAST"],
        "real_entry_order_type": ["LIMIT"],
        "real_protective_sl_order_type": ["SL"],
        "real_exit_order_type": ["LIMIT"],
        "real_product": ["NRML"],
        "real_variety": ["regular"],
        "real_exchange": ["NFO"],
    }
    if key.endswith("_mode") and key in {
        "selected_option_mode",
        "nifty_futures_mode",
        "nifty_spot_mode",
        "banknifty_mode",
    }:
        return ["ltp", "quote", "full"]
    return values.get(key, [])


def owner_for(key: str) -> ModuleOwner:
    if key.startswith(
        (
            "live_ops_",
            "day_start_",
            "pre_market_",
            "production_readiness_",
            "safety_regression_",
            "restart_recovery_",
            "eod_",
            "broker_latency_",
            "rate_limit_",
            "order_update_",
            "system_health_",
            "clock_drift_",
            "network_health_",
            "heartbeat_",
            "backup_",
            "chaos_",
            "mock_live_day_",
            "disable_live_ops",
            "ignore_",
            "allow_real_expansion_phase13",
        )
    ):
        return ModuleOwner.CORE_APP
    if key.startswith(("market_behaviour_", "ready_", "watch_", "no_trade_", "trap_", "bias_")):
        return ModuleOwner.MODULE_1_MARKET_BEHAVIOUR
    if key.startswith(("trade_strategy_", "entry_", "initial_sl_", "target_", "premium_")):
        return ModuleOwner.MODULE_2_TRADE_STRATEGY
    if key.startswith(("broker_", "real_", "real_order_", "fake_broker_", "dry_run_order_")):
        return ModuleOwner.MODULE_3_BROKER_EXECUTION
    if key.startswith(("websocket_", "market_data_", "quote_", "candle_", "tick_")):
        return ModuleOwner.MODULE_4_MARKET_DATA
    if key.startswith(("paper_", "normal_slippage", "high_volatility_slippage")):
        return ModuleOwner.MODULE_5_PAPER_BROKER
    if key.startswith(("backtest", "allow_lookahead", "same_candle", "intrabar")):
        return ModuleOwner.MODULE_6_BACKTESTING
    if key.startswith(("kite_", "static_ip", "instrument_master", "validate_session")):
        return ModuleOwner.MODULE_7_CONNECTION
    if key.startswith(("mask_", "encrypt_", "store_secrets", "expose_")):
        return ModuleOwner.SECURITY
    if key.startswith(("report",)) or key.endswith("_save_folder"):
        return ModuleOwner.REPORTS
    return ModuleOwner.CORE_APP


def category_for(key: str) -> SettingCategory:
    owner = owner_for(key)
    if key in PHASE_LOCKED_TRUE_KEYS or key in PHASE_LOCKED_FALSE_KEYS:
        return SettingCategory.REAL_MODE if "real" in key else SettingCategory.SECURITY
    owner_category = {
        ModuleOwner.MODULE_1_MARKET_BEHAVIOUR: SettingCategory.MARKET_BEHAVIOUR,
        ModuleOwner.MODULE_2_TRADE_STRATEGY: SettingCategory.TRADE_STRATEGY,
        ModuleOwner.MODULE_3_BROKER_EXECUTION: SettingCategory.BROKER_EXECUTION,
        ModuleOwner.MODULE_4_MARKET_DATA: SettingCategory.MARKET_DATA,
        ModuleOwner.MODULE_5_PAPER_BROKER: SettingCategory.PAPER_TRADING,
        ModuleOwner.MODULE_6_BACKTESTING: SettingCategory.BACKTESTING,
        ModuleOwner.MODULE_7_CONNECTION: SettingCategory.CONNECTION,
        ModuleOwner.SECURITY: SettingCategory.SECURITY,
        ModuleOwner.REPORTS: SettingCategory.REPORTS,
    }
    if key.startswith("local_server"):
        return SettingCategory.SERVER
    if key.startswith(
        (
            "live_ops_",
            "day_start_",
            "pre_market_",
            "production_readiness_",
            "safety_regression_",
            "restart_recovery_",
            "eod_",
            "broker_latency_",
            "rate_limit_",
            "order_update_",
            "system_health_",
            "clock_drift_",
            "network_health_",
            "heartbeat_",
            "backup_",
            "chaos_",
            "mock_live_day_",
        )
    ):
        return SettingCategory.REAL_MODE
    if key.startswith(("schema_", "canonical_", "global_canonical", "mapping_")):
        return SettingCategory.SCHEMA
    return owner_category.get(owner, SettingCategory.APP)


def modes_for(key: str) -> tuple[list[AppMode], list[AppMode]]:
    if key.startswith("paper_") or key in {"paper_initial_balance", "paper_fill_model"}:
        return [AppMode.PAPER], [AppMode.DRY_RUN]
    if key.startswith("backtest") or key.startswith("same_candle") or key.startswith("intrabar"):
        return [AppMode.BACKTEST], []
    if key.startswith(("broker_", "dry_run_order_", "fake_broker_")):
        return [AppMode.DRY_RUN], [AppMode.REAL]
    if key.startswith(("real_", "allow_real", "require_static_ip", "validate_session")):
        return [AppMode.REAL], [AppMode.DRY_RUN]
    if key.startswith(("websocket_", "market_data_", "selected_option", "nifty_", "banknifty")):
        return [AppMode.DRY_RUN, AppMode.REAL], [AppMode.PAPER]
    if key.startswith(("selected_", "max_trades", "daily_loss", "square_off")):
        return [AppMode.PAPER, AppMode.DRY_RUN, AppMode.REAL], [AppMode.BACKTEST]
    return [], [AppMode.BACKTEST, AppMode.PAPER, AppMode.DRY_RUN, AppMode.REAL]


def danger_for(key: str, value: Any) -> DangerLevel:
    if key in SECRET_KEYS or key in {"real_trading_enabled", "real_order_execution_enabled"}:
        return DangerLevel.CRITICAL
    if key in PHASE_LOCKED_TRUE_KEYS or key in PHASE_LOCKED_FALSE_KEYS:
        return DangerLevel.DANGEROUS
    if key.startswith(("disable_", "bypass_")):
        return DangerLevel.DANGEROUS
    if key.startswith("allow_real"):
        return DangerLevel.DANGEROUS
    if "threshold" in key or "limit" in key or "max_" in key:
        return DangerLevel.MEDIUM
    return DangerLevel.LOW


def level_for(key: str, danger: DangerLevel) -> SettingLevel:
    if danger in {DangerLevel.DANGEROUS, DangerLevel.CRITICAL}:
        return SettingLevel.DANGEROUS
    if key in {
        "api_key",
        "api_secret",
        "selected_lots",
        "selected_trade_mode",
        "paper_initial_balance",
        "backtest_initial_balance",
        "broker_execution_mode",
        "local_server_port",
    }:
        return SettingLevel.ESSENTIAL
    if danger is DangerLevel.MEDIUM or key.startswith(("max_", "minimum_", "spread_")):
        return SettingLevel.ADVANCED
    return SettingLevel.IMPORTANT


def description_for(key: str) -> str:
    curated = {
        "api_key": "Zerodha API key managed through the credential workflow.",
        "api_secret": "Zerodha API secret; backend-only and never exposed.",  # nosec
        "access_token": "Session access token; backend-only and never exposed.",  # nosec
        "request_token": (  # nosec
            "Short-lived login request token; never stored in settings exports."
        ),
        "selected_lots": "Number of option lots used by paper, dry-run, and real-review workflows.",
        "real_order_execution_enabled": (
            "Real broker order execution master flag. Phase 12 keeps it locked off; "
            "RealModeService computes controlled permission separately."
        ),
        "real_controlled_1_lot_policy_enabled": (
            "Required Phase 12 guard that limits real trading to controlled one-lot workflows."
        ),
        "max_lots_per_real_trade": "Phase 12 hard limit: one real option lot only.",
        "real_gate_token_ttl_seconds": "Fresh per-action real gate token lifetime.",
        "allow_market_orders": "Dangerous order type toggle. Market orders remain blocked.",
        "allow_sl_m_orders": "Dangerous order type toggle. SL-M orders remain blocked.",
        "broker_execution_mode": (
            "Broker execution adapter mode. Phase 12 still keeps the general broker adapter "
            "in disabled, dry-run, or fake broker mode."
        ),
        "dry_run_order_validation_enabled": (
            "Require dry-run order validation before any broker-order workflow."
        ),
        "schema_validation_required": "Require canonical schema validation at module boundaries.",
        "paper_initial_balance": "Paper balance starting value for paper-trading simulation.",
        "backtest_initial_balance": "Starting balance for backtest runs.",
        "same_candle_rule": "Backtest assumption for entry/exit occurring in the same candle.",
    }
    return curated.get(key, f"Governed Tradeplus Pro setting: {key.replace('_', ' ')}.")


def tooltip_for(key: str, danger: DangerLevel) -> str:
    if danger in {DangerLevel.DANGEROUS, DangerLevel.CRITICAL}:
        return (
            "High-risk setting. Hidden by default, requires expert review and confirmation, "
            "and may remain phase-locked."
        )
    return f"Controls {key.replace('_', ' ')}. Changes are validated and audit logged."


def min_max_for(key: str, field_info: Any) -> tuple[float | None, float | None]:
    minimum = None
    maximum = None
    for meta in getattr(field_info, "metadata", []):
        ge = getattr(meta, "ge", None)
        gt = getattr(meta, "gt", None)
        le = getattr(meta, "le", None)
        lt = getattr(meta, "lt", None)
        if ge is not None:
            minimum = float(ge)
        if gt is not None:
            minimum = float(gt)
        if le is not None:
            maximum = float(le)
        if lt is not None:
            maximum = float(lt)
    return minimum, maximum


def default_values() -> Settings:
    return Settings()
