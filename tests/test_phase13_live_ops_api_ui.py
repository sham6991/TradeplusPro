from __future__ import annotations

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.settings import Settings
from backend.core.service_container import ServiceContainer
from backend.main import app


@pytest.fixture
def isolated_client() -> Iterator[TestClient]:
    container = ServiceContainer(Settings())
    with TestClient(app) as client:
        previous = app.state.services
        app.state.services = container
        try:
            yield client
        finally:
            app.state.services = previous


def test_phase13_live_ops_endpoints_are_registered_and_safe(
    isolated_client: TestClient,
) -> None:
    client = isolated_client
    endpoints = (
        "/api/live-ops/status",
        "/api/live-ops/day-start/latest",
        "/api/live-ops/pre-market/latest",
        "/api/live-ops/session-monitor",
        "/api/live-ops/broker-latency",
        "/api/live-ops/rate-limits",
        "/api/live-ops/websocket-health",
        "/api/live-ops/order-update-health",
        "/api/live-ops/system-health",
        "/api/live-ops/clock-drift",
        "/api/live-ops/network-health",
        "/api/live-ops/heartbeat",
        "/api/live-ops/incidents",
        "/api/live-ops/restart-recovery/latest",
        "/api/live-ops/eod/latest",
        "/api/live-ops/chaos/drills",
        "/api/live-ops/production-readiness",
        "/api/live-ops/parity",
        "/api/live-ops/safety-regression",
    )
    for endpoint in endpoints:
        response = client.get(endpoint)
        assert response.status_code == 200, endpoint
        assert response.json()["success"] is True, endpoint

    serialized = str([client.get(endpoint).json() for endpoint in endpoints]).lower()
    assert "access_token" not in serialized
    assert "api_secret" not in serialized
    assert "request_token" not in serialized


def test_live_ops_post_endpoints_support_default_safe_runs(
    isolated_client: TestClient,
) -> None:
    client = isolated_client
    for endpoint in (
        "/api/live-ops/day-start/run",
        "/api/live-ops/pre-market/run",
        "/api/live-ops/restart-recovery/validate",
        "/api/live-ops/eod/reconcile",
        "/api/live-ops/eod/squareoff-review",
        "/api/live-ops/reports/finalize",
        "/api/live-ops/backup/create",
        "/api/live-ops/backup/restore-preview",
        "/api/live-ops/audit/integrity-check",
        "/api/live-ops/chaos/run",
        "/api/live-ops/mock-live-day/run",
    ):
        response = client.post(endpoint, json={})
        assert response.status_code == 200, endpoint
        assert response.json()["success"] is True, endpoint


def test_live_ops_ui_is_visible_and_real_mode_stays_locked_until_readiness(
    isolated_client: TestClient,
) -> None:
    client = isolated_client

    shell = client.get("/api/ui/app-shell").json()["data"]
    dashboard = client.get("/api/ui/dashboard").json()["data"]
    frontend = client.get("/").text

    assert any(item["route"] == "/live-ops" for item in shell["navigation"])
    assert any(card["module_id"] == "live_ops" for card in dashboard["module_cards"])
    assert "Live Operations" in frontend
    assert "Expansion locked" in frontend
    assert client.get("/live-ops").status_code == 200
    assert client.get("/api/real-mode/status").json()["data"]["real_order_allowed"] is False


def test_live_ops_readiness_is_required_before_real_arm_api(
    isolated_client: TestClient,
) -> None:
    client = isolated_client
    client.post(
        "/api/real-mode/confirm-risk",
        json={
            "confirmation_phrase": "I ACCEPT REAL MONEY RISK",
            "selected_lots_confirmed": True,
            "selected_contracts_confirmed": True,
            "protective_sl_required_confirmed": True,
            "no_market_order_confirmed": True,
            "risk_disclosure_accepted": True,
        },
    )
    readiness = client.post(
        "/api/real-mode/readiness/run",
        json={
            "mocked_all_gates_pass": True,
            "selected_ce_contract": "NIFTYMOCK25000CE",
            "selected_pe_contract": "NIFTYMOCK25000PE",
            "selected_lots": 1,
            "lot_size": 75,
            "tick_size": 0.05,
        },
    ).json()

    assert readiness["data"]["ready_for_real_controlled_1_lot"] is True
    armed = client.post("/api/real-mode/arm").json()
    assert armed["success"] is False
    assert "Phase 13 live-ops production readiness" in armed["message"]

    healthy = {"mock_healthy": True}
    assert client.post("/api/live-ops/day-start/run", json=healthy).json()["success"] is True
    assert client.post("/api/live-ops/pre-market/run", json=healthy).json()["success"] is True
    assert client.get("/api/live-ops/production-readiness").json()["data"][
        "ready_for_controlled_1_lot"
    ] is True
    armed = client.post("/api/real-mode/arm").json()
    assert armed["success"] is True
