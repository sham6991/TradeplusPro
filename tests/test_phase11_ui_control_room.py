from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from app.settings import Settings
from backend.core.service_container import ServiceContainer
from backend.main import app

client = TestClient(app)


def test_ui_state_service_registered_and_app_shell_is_safe() -> None:
    container = ServiceContainer(Settings())

    assert container.ui_state_service.get_status().status == "READY"
    shell = container.ui_state_service.get_app_shell_snapshot()
    assert shell.phase == 14
    assert shell.real_trading_locked is True
    assert shell.mode_badge.real_money_active is False
    assert any(item.route == "/dashboard" for item in shell.navigation)
    assert any("LOCKED" in item.value.upper() for item in shell.top_status)


def test_phase11_ui_snapshot_endpoints_contracts_and_locks() -> None:
    for endpoint in (
        "/api/ui/app-shell",
        "/api/ui/dashboard",
        "/api/ui/alerts",
        "/api/ui/navigation",
        "/api/ui/top-status",
        "/api/ui/bottom-status",
        "/api/ui/right-panel",
        "/api/ui/safety-checklist",
        "/api/ui/real-mode-readiness",
        "/api/ui/reports",
        "/api/ui/frontend-config",
        "/api/ui/actions",
    ):
        response = client.get(endpoint)
        assert response.status_code == 200, endpoint
        assert response.json()["success"] is True, endpoint

    shell = client.get("/api/ui/app-shell").json()["data"]
    assert shell["phase"] == 14
    assert shell["real_trading_locked"] is True
    assert shell["current_mode"] == "DRY_RUN"

    dashboard = client.get("/api/ui/dashboard").json()["data"]
    module_ids = {card["module_id"] for card in dashboard["module_cards"]}
    assert {
        "connection",
        "market_data",
        "market_behaviour",
        "trade_strategy",
        "broker_execution",
        "real_mode",
        "live_ops",
        "paper",
        "backtesting",
        "settings",
    }.issubset(module_ids)
    assert dashboard["safety_summary"]["real_order_execution_allowed"] is False

    alerts = client.get("/api/ui/alerts").json()["data"]
    assert any(item["alert_id"] == "REAL_TRADING_LOCKED" for item in alerts["alerts"])


def test_frontend_config_bounded_polling_no_secrets_and_safe_actions() -> None:
    config = client.get("/api/ui/frontend-config").json()["data"]
    assert config["phase"] == 14
    assert config["api_base_path"] == "/api"
    assert config["real_trading_locked"] is True
    assert config["secrets_exposed"] is False
    assert max(config["polling_intervals_ms"].values()) <= 5000
    assert config["polling_intervals_ms"]["settings"] == 0

    actions = client.get("/api/ui/actions").json()["data"]
    real_actions = [item for item in actions if item.get("real_order_action")]
    assert real_actions
    assert all(item.get("locked") is True for item in real_actions)

    serialized = str(
        {
            "shell": client.get("/api/ui/app-shell").json(),
            "dashboard": client.get("/api/ui/dashboard").json(),
            "config": config,
            "actions": actions,
        }
    ).lower()
    assert "sample-api-secret" not in serialized
    assert "fake-access-token-never-expose" not in serialized
    assert "fake-request-token" not in serialized


def test_real_mode_readiness_and_broker_real_entry_remain_locked() -> None:
    readiness = client.get("/api/ui/real-mode-readiness").json()["data"]
    assert readiness["mode"] == "REAL"
    assert readiness["locked"] is True
    assert readiness["real_order_execution_allowed"] is False
    assert readiness["checklist"]["real_order_execution_allowed"] is False

    health = client.get("/health").json()
    assert health["phase"] == 14
    assert health["real_trading_enabled"] is False

    broker = client.get("/api/broker-execution/status").json()["data"]
    assert broker["real_order_placement_locked"] is True
    assert broker["real_order_execution_enabled"] is False

    real = client.post("/api/broker-execution/real/entry", json={}).json()
    assert real["success"] is False
    assert real["data"]["real_order_sent"] is False


def test_spa_serving_preserves_api_health_and_kite_routes() -> None:
    for route in (
        "/",
        "/dashboard",
        "/connection",
        "/contracts",
        "/market-data",
        "/execution",
        "/live-ops",
        "/settings",
        "/safety",
        "/help",
    ):
        response = client.get(route)
        assert response.status_code == 200, route
        assert "Tradeplus Pro" in response.text
        assert "Control Room" in response.text

    assert client.get("/api/status").status_code == 200
    assert client.get("/health").status_code == 200
    callback = client.get("/kite/callback")
    assert callback.status_code in {200, 400}
    assert "No token or secret is displayed" in callback.text


def test_frontend_has_no_direct_kite_or_real_order_browser_logic() -> None:
    frontend = Path("frontend/index.html").read_text(encoding="utf-8").lower()
    assert "kiteconnect" not in frontend
    assert "kite.trade" not in frontend
    assert "place_order" not in frontend
    assert "modify_order" not in frontend
    assert "cancel_order" not in frontend
    assert "/api/broker-execution/real/entry" not in frontend
    assert "sample-api-secret" not in frontend
    assert "fake-access-token-never-expose" not in frontend
    assert "fake-request-token" not in frontend
    assert "no general real order sent" in frontend
    assert "document.visibilitystate" in frontend
