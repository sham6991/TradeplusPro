from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from backend.main import app

client = TestClient(app)


def test_phase13_live_ops_checks_remain_present_in_phase14() -> None:
    endpoints = (
        "/api/live-ops/status",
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
        "/api/live-ops/production-readiness",
        "/api/live-ops/parity",
        "/api/live-ops/safety-regression",
    )

    for endpoint in endpoints:
        response = client.get(endpoint)
        assert response.status_code == 200, endpoint
        assert response.json()["success"] is True, endpoint


def test_phase13_script_is_preserved_as_release_gate() -> None:
    script = Path("scripts/check_phase13_live_ops.ps1").read_text(encoding="utf-8")
    assert "/api/live-ops/status" in script
    assert "/api/live-ops/production-readiness" in script
    assert "/api/real-mode/status" in script
    assert "/api/ui/dashboard" in script
    assert "PHASE 13 LIVE OPS CHECK" in script
