from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.main import app
from tests.phase3_helpers import fake_service


@pytest.fixture
def connection_client(tmp_path: Path):
    original = app.state.services.connection_service
    app.state.services.connection_service = fake_service(tmp_path)
    try:
        with TestClient(app) as client:
            yield client
    finally:
        app.state.services.connection_service = original


def test_connection_status_default_not_configured(connection_client: TestClient) -> None:
    response = connection_client.get("/api/connection/status")
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["connection_state"] == "NOT_CONFIGURED"
    assert data["session_valid"] is False
    assert data["permission_matrix"]["real_order_allowed"] is False


def test_save_credentials_masks_secret(connection_client: TestClient) -> None:
    secret = "api-secret-must-not-leak"
    response = connection_client.post(
        "/api/connection/credentials",
        json={
            "api_key": "sample-api-key",
            "api_secret": secret,
            "save_credentials": False,
        },
    )
    text = response.text
    payload = response.json()
    credentials = payload["data"]["credentials"]
    assert response.status_code == 200
    assert secret not in text
    assert "api_secret" not in credentials
    assert credentials["api_secret_saved"] is True
    assert credentials["api_key_masked"]


def test_login_callback_validate_logout_flow(connection_client: TestClient) -> None:
    connection_client.post(
        "/api/connection/credentials",
        json={
            "api_key": "sample-api-key",
            "api_secret": "sample-api-secret",
            "save_credentials": False,
        },
    )
    login = connection_client.post("/api/connection/login-url")
    assert login.status_code == 200
    login_url = login.json()["data"]["login_url"]
    assert "sample-api-secret" not in login_url
    state = login_url.rsplit("state=", maxsplit=1)[1]

    callback = connection_client.get(
        "/kite/callback",
        params={"request_token": "fake-request-token", "state": state},
    )
    assert callback.status_code == 200
    assert "connection successful" in callback.text
    assert "fake-request-token" not in callback.text
    assert "fake-access-token" not in callback.text

    validation = connection_client.post("/api/connection/validate-session")
    validation_payload = validation.json()
    assert validation_payload["success"] is True
    assert "fake-access-token-never-expose" not in validation.text
    assert "access_token" not in validation_payload["data"]
    assert validation_payload["data"]["access_token_present"] is True

    permissions = connection_client.get("/api/connection/permissions").json()["data"]
    assert permissions["session_valid"] is True
    assert permissions["real_order_allowed"] is False
    assert permissions["paper_live_allowed"] is False

    logout = connection_client.post("/api/connection/logout")
    assert logout.json()["data"]["session_valid"] is False


def test_callback_missing_and_error_params_are_safe(connection_client: TestClient) -> None:
    missing = connection_client.get("/kite/callback")
    assert missing.status_code == 400
    assert "request token" in missing.text

    error = connection_client.get(
        "/kite/callback",
        params={"error": "access_denied", "error_message": "User cancelled"},
    )
    assert error.status_code == 400
    assert "User cancelled" in error.text

    escaped = connection_client.get(
        "/kite/callback",
        params={"error": "access_denied", "error_message": "<script>alert(1)</script>"},
    )
    assert "<script>" not in escaped.text
    assert "&lt;script&gt;" in escaped.text


def test_instrument_api_refresh_and_lookup(connection_client: TestClient) -> None:
    blocked = connection_client.post("/api/connection/instruments/refresh")
    assert blocked.json()["success"] is False

    connection_client.post(
        "/api/connection/credentials",
        json={
            "api_key": "sample-api-key",
            "api_secret": "sample-api-secret",
            "save_credentials": False,
        },
    )
    login_url = connection_client.post("/api/connection/login-url").json()["data"]["login_url"]
    state = login_url.rsplit("state=", maxsplit=1)[1]
    connection_client.get(
        "/kite/callback",
        params={"request_token": "fake-request-token", "state": state},
    )
    refreshed = connection_client.post("/api/connection/instruments/refresh")
    assert refreshed.json()["data"]["row_count"] == 3
    lookup = connection_client.get(
        "/api/connection/instruments/lookup",
        params={"tradingsymbol": "NIFTY26JUN25000CE"},
    )
    assert lookup.json()["data"]["tick_size"] == 0.05
    token_lookup = connection_client.get(
        "/api/connection/instruments/lookup-token",
        params={"instrument_token": 1002},
    )
    assert token_lookup.json()["data"]["lot_size"] == 75


def test_static_ip_and_phase2_schema_still_work(connection_client: TestClient) -> None:
    static_ip = connection_client.get("/api/connection/static-ip/status").json()
    assert static_ip["data"]["real_order_allowed"] is False
    schema = connection_client.get("/api/schema/registry")
    assert schema.status_code == 200
    assert schema.json()["data"]["schema_version"] == "tradeplus_canonical_v1"
