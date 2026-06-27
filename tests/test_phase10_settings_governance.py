from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.settings import Settings
from backend.contracts.settings import (
    DANGEROUS_CONFIRMATION_PHRASE,
    SettingsRegistryEntry,
)
from backend.core.enums import AppMode, DangerLevel, SettingCategory
from backend.core.service_container import ServiceContainer
from backend.main import app
from backend.modules.settings.duplicate_detector import DuplicateSettingsDetector


def service():
    return ServiceContainer(Settings()).settings_service


def test_settings_service_registered_and_registry_has_metadata() -> None:
    container = ServiceContainer(Settings())
    svc = container.settings_service
    snapshot = svc.get_registry()
    assert snapshot.total_settings >= len(Settings.model_fields)
    assert snapshot.exact_duplicate_count == 0
    assert container.settings_service is svc
    for entry in snapshot.entries:
        assert entry.setting_key
        assert entry.display_name
        assert entry.module_owner
        assert entry.category
        assert entry.description
        assert entry.tooltip
        assert entry.safe_default_reason


def test_duplicate_detector_exact_semantic_and_dangerous_duplicates() -> None:
    detector = DuplicateSettingsDetector()
    base = SettingsRegistryEntry(
        setting_key="allow_market_orders",
        display_name="Allow Market Orders",
        category=SettingCategory.BROKER_EXECUTION,
        description="canonical",
        tooltip="danger",
        default_value=False,
        current_value=False,
        safe_default_reason="safe",
        danger_level=DangerLevel.DANGEROUS,
    )
    exact = detector.detect([base, base])
    assert any(report.duplicate_group_id == "exact:allow_market_orders" for report in exact)
    alias = base.model_copy(update={"setting_key": "allow_market_order"})
    semantic = detector.detect([base, alias])
    assert any(report.canonical_key == "allow_market_orders" for report in semantic)
    with pytest.raises(ValueError):
        detector.assert_no_blocking_duplicates([base, base])


def test_basic_view_masks_secrets_and_hides_dangerous() -> None:
    svc = service()
    basic = svc.list_settings(view="basic")
    assert "real_order_execution_enabled" not in {entry.setting_key for entry in basic}
    all_settings = {entry.setting_key: entry for entry in svc.list_settings()}
    assert all_settings["api_secret"].current_value == "[MANAGED_BY_CREDENTIAL_VAULT]"
    assert all_settings["access_token"].current_value == "[MANAGED_BY_CREDENTIAL_VAULT]"
    dangerous = svc.get_dangerous_settings(expert_mode=True)
    assert any(entry.setting_key == "allow_market_orders" for entry in dangerous)
    assert svc.get_dangerous_settings(expert_mode=False) == []


@pytest.mark.parametrize(
    "setting_key,value",
    [
        ("real_order_execution_enabled", True),
        ("allow_market_orders", True),
        ("allow_sl_m_orders", True),
        ("disable_protective_sl", True),
        ("disable_dry_run_validation", True),
        ("require_pre_order_checklist", False),
        ("bypass_pre_order_checklist", True),
    ],
)
def test_dangerous_phase_locked_changes_blocked(setting_key: str, value: bool) -> None:
    svc = service()
    blocked = svc.update_setting(setting_key, value, confirmation=DANGEROUS_CONFIRMATION_PHRASE)
    assert blocked.success is False
    assert blocked.safety.phase_locked or blocked.validation.phase_locked
    assert svc.get_audit_log()[-1].success is False


def test_dangerous_change_requires_exact_confirmation() -> None:
    svc = service()
    missing = svc.update_setting("allow_market_orders", True)
    assert missing.success is False
    assert "confirmation" in missing.message.lower()
    wrong = svc.update_setting("allow_market_orders", True, confirmation="YES")
    assert wrong.success is False


def test_safe_update_validates_audits_and_restart_flag() -> None:
    svc = service()
    result = svc.update_setting("local_server_port", 8001, changed_by="tester", reason="test")
    assert result.success is True
    assert result.validation.requires_restart is True
    assert result.current_value == 8001
    assert svc.get_audit_log()[-1].action == "setting_change"
    invalid = svc.update_setting("local_server_port", 80)
    assert invalid.success is False


def test_validation_rules_for_balances_lots_enums_and_limits() -> None:
    svc = service()
    assert not svc.update_setting("paper_initial_balance", 0).success
    assert not svc.update_setting("backtest_initial_balance", -1).success
    assert not svc.update_setting("selected_lots", 0).success
    assert not svc.update_setting("same_candle_rule", "MAGIC").success
    assert not svc.update_setting("broker_modification_hard_limit", 26).success


def test_dependency_blocks_active_trade_paper_trade_backtest_and_pending_order() -> None:
    svc = service()
    svc.set_runtime_state(active_trade_exists=True)
    assert not svc.update_setting("selected_lots", 2).success
    svc = service()
    svc.set_runtime_state(active_paper_trade_exists=True)
    assert not svc.update_setting("paper_initial_balance", 200000).success
    svc = service()
    svc.set_runtime_state(backtest_running=True)
    assert not svc.update_setting("same_candle_rule", "ALLOW_WITH_TICK_DATA_ONLY").success
    svc = service()
    svc.set_runtime_state(pending_order_exists=True)
    assert not svc.update_setting("broker_execution_mode", "FAKE_BROKER").success


def test_mode_filter_and_real_review_do_not_unlock_execution() -> None:
    svc = service()
    paper = svc.filter_by_mode(AppMode.PAPER)
    assert any(entry.setting_key == "paper_initial_balance" for entry in paper.settings)
    backtest = svc.filter_by_mode(AppMode.BACKTEST)
    assert any(entry.setting_key == "backtest_initial_balance" for entry in backtest.settings)
    dry = svc.filter_by_mode(AppMode.DRY_RUN)
    assert any(entry.setting_key == "broker_execution_mode" for entry in dry.settings)
    real = svc.get_mode_review(AppMode.REAL)
    assert real.real_order_execution_allowed is False
    assert real.ready is False
    assert any("locked" in reason.lower() for reason in real.blocked_reasons)


def test_mode_switch_guard_blocks_unsafe_state() -> None:
    svc = service()
    svc.set_runtime_state(active_paper_trade_exists=True)
    blocked = svc.request_mode_switch(AppMode.REAL)
    assert blocked.allowed is False
    assert "active paper trade exists" in blocked.block_reasons
    svc = service()
    svc.set_runtime_state(pending_real_order_exists=True, reconciliation_required=True)
    blocked = svc.request_mode_switch(AppMode.DRY_RUN)
    assert blocked.allowed is False


def test_setup_wizard_profiles_search_review_import_export_reset_and_ui() -> None:
    svc = service()
    wizard = svc.get_wizard_status(AppMode.PAPER)
    assert wizard.total_steps >= 3
    assert any(step.step_id == "paper_balance" for step in wizard.steps)
    real_wizard = svc.get_wizard_status(AppMode.REAL)
    assert any(step.blocked for step in real_wizard.steps)
    profile_ids = {profile.profile_id for profile in svc.list_profiles()}
    assert {
        "SAFE_BEGINNER",
        "SCALPING_PAPER",
        "DEBUG_OPTIMISTIC",
        "SCALPING_REAL_CONSERVATIVE",
    }.issubset(profile_ids)
    debug = [
        profile for profile in svc.list_profiles() if profile.profile_id == "DEBUG_OPTIMISTIC"
    ][0]
    assert debug.real_ready is False
    profile_result = svc.load_profile("SCALPING_PAPER")
    assert all(item.success for item in profile_result)
    search = svc.search_settings("paper balance")
    assert any(item.setting_key == "paper_initial_balance" for item in search.results)
    hidden = svc.search_settings("market orders")
    assert hidden.dangerous_hidden_count >= 1
    export = svc.export_settings()
    assert "api_secret" not in export.settings
    assert "access_token" not in export.settings
    preview = svc.import_preview({"settings": {"selected_lots": 2, "api_secret": "NOPE"}})
    assert preview.valid is True
    assert "selected_lots" in preview.changed_settings
    assert "api_secret" in preview.secret_keys_preserved
    reset = svc.reset_settings("all_non_sensitive")
    assert reset.success is True
    ui = svc.get_ui_settings()
    assert ui.default_landing_page == "settings"


def test_import_blocks_dangerous_enable_and_reset_blocks_during_active_trade() -> None:
    svc = service()
    preview = svc.import_preview({"settings": {"allow_market_orders": True}})
    assert preview.valid is False
    assert "allow_market_orders" in preview.blocked_settings
    svc.set_runtime_state(active_trade_exists=True)
    reset = svc.reset_settings("all_non_sensitive")
    assert reset.success is False


def test_settings_api_endpoints_and_secret_safety() -> None:
    client = TestClient(app)
    endpoints = (
        "/api/settings/registry",
        "/api/settings",
        "/api/settings/all",
        "/api/settings/api_secret",
        "/api/settings/mode/PAPER",
        "/api/settings/review/PAPER",
        "/api/settings/search?q=paper",
        "/api/settings/audit",
        "/api/settings/dangerous?expert_mode=true",
        "/api/settings/export/preview",
        "/api/settings/wizard/status",
        "/api/settings/wizard/steps",
        "/api/settings/profiles",
        "/api/settings/profiles/SAFE_BEGINNER",
        "/api/settings/ui/defaults",
    )
    for endpoint in endpoints:
        response = client.get(endpoint)
        assert response.status_code == 200, endpoint
        serialized = response.text.lower()
        assert "sample-api-secret" not in serialized
        assert "fake-access-token-never-expose" not in serialized
        assert "fake-request-token" not in serialized
    safe = client.post(
        "/api/settings/local_server_port",
        json={"value": 8002, "changed_by": "pytest", "reason": "safe update"},
    )
    assert safe.status_code == 200
    assert safe.json()["success"] is True
    invalid = client.post("/api/settings/local_server_port", json={"value": 1})
    assert invalid.json()["success"] is False
    dangerous = client.post(
        "/api/settings/dangerous/real_order_execution_enabled",
        json={"value": True, "confirmation": DANGEROUS_CONFIRMATION_PHRASE},
    )
    assert dangerous.json()["success"] is False
    mode = client.post("/api/settings/mode/switch", json={"mode": "PAPER"})
    assert mode.status_code == 200
    assert (
        client.post(
            "/api/settings/import/preview", json={"settings": {"selected_lots": 3}}
        ).status_code
        == 200
    )
    assert (
        client.post(
            "/api/settings/profiles/save-custom",
            json={
                "profile_id": "PYTEST_CUSTOM",
                "display_name": "Pytest Custom",
                "mode": "PAPER",
                "settings": {"selected_lots": 1},
            },
        ).status_code
        == 200
    )


def test_phase10_settings_and_phase11_ui_still_keep_real_trading_locked() -> None:
    client = TestClient(app)
    health = client.get("/health").json()
    assert health["phase"] == 14
    assert health["real_trading_enabled"] is False
    broker = client.get("/api/broker-execution/status").json()["data"]
    assert broker["real_order_placement_locked"] is True
    assert broker["real_order_execution_enabled"] is False
    real = client.post("/api/broker-execution/real/entry", json={}).json()
    assert real["success"] is False
    assert real["data"]["real_order_sent"] is False
    assert client.get("/api/trade-strategy/status").status_code == 200
    assert client.get("/api/market-behaviour/status").status_code == 200
    assert client.get("/api/paper/status").status_code == 200
    assert client.get("/api/backtesting/status").status_code == 200
    assert client.get("/api/market-data/status").status_code == 200
    assert client.get("/api/connection/status").status_code == 200
    assert client.get("/api/schema/registry").status_code == 200
