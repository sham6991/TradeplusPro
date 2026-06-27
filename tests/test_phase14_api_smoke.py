from __future__ import annotations

from fastapi.testclient import TestClient

from backend.main import app

client = TestClient(app)


def test_phase14_core_api_smoke_endpoints() -> None:
    endpoints = (
        "/api/status",
        "/api/settings/registry",
        "/api/settings",
        "/api/settings/mode/PAPER",
        "/api/settings/review/PAPER",
        "/api/settings/review/REAL",
        "/api/settings/wizard/status",
        "/api/settings/profiles",
        "/api/settings/audit",
        "/api/connection/status",
        "/api/connection/permissions",
        "/api/market-data/status",
        "/api/market-data/freshness",
        "/api/market-data/quality",
        "/api/market-behaviour/status",
        "/api/trade-strategy/status",
        "/api/broker-execution/status",
        "/api/paper/status",
        "/api/backtesting/status",
        "/api/real-mode/status",
        "/api/real-mode/readiness",
        "/api/real-mode/unlock-session",
        "/api/live-ops/status",
        "/api/live-ops/production-readiness",
        "/api/ui/app-shell",
        "/api/ui/dashboard",
        "/api/ui/real-mode-readiness",
    )

    for endpoint in endpoints:
        response = client.get(endpoint)
        assert response.status_code == 200, endpoint
        assert response.json()["success"] is True, endpoint


def test_phase14_static_routes_are_meaningful_control_room_pages() -> None:
    routes = (
        "/",
        "/dashboard",
        "/connection",
        "/contracts",
        "/market-data",
        "/behaviour",
        "/strategy",
        "/execution",
        "/live-ops",
        "/paper",
        "/backtesting",
        "/settings",
        "/reports",
        "/logs",
        "/safety",
        "/help",
    )

    for route in routes:
        response = client.get(route)
        assert response.status_code == 200, route
        assert "Tradeplus Pro" in response.text
        assert "Control Room" in response.text
        assert "CONTROLLED 1-LOT ONLY" in response.text

