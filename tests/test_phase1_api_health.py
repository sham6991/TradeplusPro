from fastapi.testclient import TestClient

from backend.main import app

client = TestClient(app)


def test_status_endpoint() -> None:
    response = client.get("/api/status")
    assert response.status_code == 200
    payload = response.json()
    assert payload["success"] is True
    assert payload["data"]["app_name"] == "Tradeplus Pro"
    assert payload["data"]["phase"] == 14
    assert payload["data"]["real_trading_enabled"] is False
    assert payload["data"]["connection"]["real_order_allowed"] is False
    assert payload["data"]["market_behaviour"]["trade_permission"] == "NO_TRADE"
    assert payload["data"]["broker_execution"]["real_order_allowed"] is False


def test_modules_settings_and_safety_endpoints() -> None:
    modules = client.get("/api/modules/status").json()
    assert modules["success"] is True
    assert modules["data"]["broker_execution"]["status"] == "READY"
    assert modules["data"]["live_ops"]["status"] == "READY"
    assert modules["data"]["broker_execution"]["real_order_placement_locked"] is True

    settings = client.get("/api/settings").json()
    serialized = str(settings).lower()
    assert settings["success"] is True
    assert "sample-api-secret" not in serialized
    assert "fake-access-token-never-expose" not in serialized
    assert "fake-request-token" not in serialized
    by_key = {entry["setting_key"]: entry for entry in settings["data"]}
    assert by_key["api_secret"]["current_value"] == "[MANAGED_BY_CREDENTIAL_VAULT]"
    assert by_key["api_key"]["current_value"] == "[MANAGED_BY_CREDENTIAL_VAULT]"

    safety = client.get("/api/safety").json()
    assert safety["data"]["real_trading_enabled"] is False
    assert safety["data"]["no_order_routes_enabled"] is True
    assert safety["data"]["canonical_schema_required"] is True
