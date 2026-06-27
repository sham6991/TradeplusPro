# Test Quality Audit

Generated: 2026-06-27T09:15:07

## Summary

Total test files: 71

```json
{
  "meaningful_behavior": 71,
  "shallow_existence": 0,
  "safety": 11,
  "ui": 5,
  "api": 22,
  "skipped": 0,
  "xfail": 0
}
```

## Test Classification

| path | classification | assertions | api_calls | safety | ui |
| --- | --- | --- | --- | --- | --- |
| tests/test_app.py | meaningful_behavior | 5 | 4 | False | False |
| tests/test_contracts.py | meaningful_behavior | 5 | 0 | False | False |
| tests/test_devils_audit_api_truth.py | meaningful_behavior | 6 | 0 | False | False |
| tests/test_devils_audit_final_trust.py | meaningful_behavior | 5 | 0 | False | False |
| tests/test_devils_audit_module_reality.py | meaningful_behavior | 9 | 0 | False | False |
| tests/test_devils_audit_no_real_expansion.py | meaningful_behavior | 11 | 0 | True | False |
| tests/test_devils_audit_placeholder_detection.py | meaningful_behavior | 3 | 0 | False | False |
| tests/test_devils_audit_safety_invariants.py | meaningful_behavior | 2 | 0 | True | False |
| tests/test_devils_audit_secret_safety.py | meaningful_behavior | 2 | 0 | True | False |
| tests/test_devils_audit_ui_quality.py | meaningful_behavior | 9 | 0 | False | True |
| tests/test_phase10_settings_governance.py | meaningful_behavior | 88 | 34 | False | False |
| tests/test_phase11_ui_control_room.py | meaningful_behavior | 53 | 34 | False | True |
| tests/test_phase12_real_mode.py | meaningful_behavior | 55 | 22 | True | False |
| tests/test_phase13_live_ops_api_ui.py | meaningful_behavior | 20 | 30 | False | True |
| tests/test_phase13_live_ops_service.py | meaningful_behavior | 60 | 0 | False | False |
| tests/test_phase14_api_smoke.py | meaningful_behavior | 6 | 4 | False | False |
| tests/test_phase14_final_acceptance.py | meaningful_behavior | 18 | 4 | False | False |
| tests/test_phase14_phase13_checks.py | meaningful_behavior | 7 | 2 | False | False |
| tests/test_phase14_real_mode_safety.py | meaningful_behavior | 31 | 6 | True | False |
| tests/test_phase14_release_scripts.py | meaningful_behavior | 9 | 0 | False | False |
| tests/test_phase14_secret_safety.py | meaningful_behavior | 5 | 2 | True | False |
| tests/test_phase14_ui_polish.py | meaningful_behavior | 22 | 7 | False | True |
| tests/test_phase1_api_health.py | meaningful_behavior | 21 | 8 | False | False |
| tests/test_phase1_contracts.py | meaningful_behavior | 13 | 0 | False | False |
| tests/test_phase1_no_dangerous_routes.py | meaningful_behavior | 3 | 0 | False | False |
| tests/test_phase1_safety_defaults.py | meaningful_behavior | 24 | 0 | True | False |
| tests/test_phase1_service_container.py | meaningful_behavior | 9 | 2 | False | False |
| tests/test_phase2_csv_mapping.py | meaningful_behavior | 15 | 0 | False | False |
| tests/test_phase2_csv_normalization.py | meaningful_behavior | 7 | 0 | False | False |
| tests/test_phase2_data_quality.py | meaningful_behavior | 7 | 0 | False | False |
| tests/test_phase2_data_validation.py | meaningful_behavior | 18 | 0 | False | False |
| tests/test_phase2_file_detection.py | meaningful_behavior | 6 | 0 | False | False |
| tests/test_phase2_safety_blocks.py | meaningful_behavior | 15 | 0 | True | False |
| tests/test_phase2_schema_api.py | meaningful_behavior | 13 | 14 | False | False |
| tests/test_phase2_schema_registry.py | meaningful_behavior | 6 | 0 | False | False |
| tests/test_phase3_client_factory.py | meaningful_behavior | 5 | 0 | False | False |
| tests/test_phase3_connection_api.py | meaningful_behavior | 36 | 40 | False | False |
| tests/test_phase3_connection_settings.py | meaningful_behavior | 16 | 0 | False | False |
| tests/test_phase3_credential_masking.py | meaningful_behavior | 7 | 0 | False | False |
| tests/test_phase3_instrument_master.py | meaningful_behavior | 11 | 0 | False | False |
| tests/test_phase3_no_real_orders.py | meaningful_behavior | 9 | 0 | True | False |
| tests/test_phase3_permission_matrix.py | meaningful_behavior | 13 | 0 | False | False |
| tests/test_phase3_real_adapter_contract.py | meaningful_behavior | 15 | 0 | False | False |
| tests/test_phase3_secret_safety.py | meaningful_behavior | 2 | 0 | True | False |
| tests/test_phase3_session_lifecycle.py | meaningful_behavior | 23 | 0 | False | False |
| tests/test_phase4_backlog_reconnect.py | meaningful_behavior | 5 | 0 | False | False |
| tests/test_phase4_candle_builder.py | meaningful_behavior | 8 | 0 | False | True |
| tests/test_phase4_connection_integration.py | meaningful_behavior | 7 | 0 | False | False |
| tests/test_phase4_freshness_quality.py | meaningful_behavior | 7 | 0 | False | False |
| tests/test_phase4_latest_tick_store.py | meaningful_behavior | 6 | 0 | False | False |
| tests/test_phase4_market_data_api.py | meaningful_behavior | 15 | 22 | False | False |
| tests/test_phase4_settings.py | meaningful_behavior | 10 | 0 | False | False |
| tests/test_phase4_subscription_registry.py | meaningful_behavior | 4 | 0 | False | False |
| tests/test_phase4_tick_normalizer.py | meaningful_behavior | 9 | 0 | False | False |
| tests/test_phase4_websocket_parser.py | meaningful_behavior | 5 | 0 | False | False |
| tests/test_phase5_account_ledger.py | meaningful_behavior | 10 | 0 | False | False |
| tests/test_phase5_api.py | meaningful_behavior | 17 | 30 | False | False |
| tests/test_phase5_fills_orders.py | meaningful_behavior | 32 | 0 | False | False |
| tests/test_phase5_sl_readiness_exports.py | meaningful_behavior | 18 | 0 | False | False |
| tests/test_phase6_api.py | meaningful_behavior | 14 | 28 | False | False |
| tests/test_phase6_dataset_alignment_clock.py | meaningful_behavior | 10 | 0 | False | False |
| tests/test_phase6_exports_safety.py | meaningful_behavior | 9 | 0 | True | False |
| tests/test_phase6_runner_orders_metrics.py | meaningful_behavior | 34 | 0 | False | False |
| tests/test_phase7_market_behaviour.py | meaningful_behavior | 64 | 0 | False | False |
| tests/test_phase7_market_behaviour_api.py | meaningful_behavior | 20 | 26 | False | False |
| tests/test_phase8_trade_strategy.py | meaningful_behavior | 54 | 0 | False | False |
| tests/test_phase8_trade_strategy_api.py | meaningful_behavior | 15 | 14 | False | False |
| tests/test_phase9_broker_core.py | meaningful_behavior | 40 | 0 | False | False |
| tests/test_phase9_recovery_api.py | meaningful_behavior | 18 | 14 | False | False |
| tests/test_settings.py | meaningful_behavior | 29 | 0 | False | False |
| tests/test_structure.py | meaningful_behavior | 16 | 0 | False | False |

## Findings

_No rows._
