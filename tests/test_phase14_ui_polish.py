from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from backend.main import app

client = TestClient(app)


def test_app_shell_uses_text_navigation_without_raw_icon_keys() -> None:
    shell = client.get("/api/ui/app-shell").json()["data"]
    raw_icon_keys = {"grid", "plug", "target", "pulse", "compass", "shield", "zap"}

    assert shell["phase"] == 14
    assert shell["release_candidate_version"] == "0.14.0-rc1"
    assert shell["real_mode_limitation"] == "CONTROLLED_1_LOT_ONLY"
    assert shell["real_expansion_allowed"] is False
    assert all(item["label"].lower() not in raw_icon_keys for item in shell["navigation"])
    assert all(not item.get("icon") for item in shell["navigation"])


def test_alerts_have_severity_module_age_and_action() -> None:
    alerts = client.get("/api/ui/alerts").json()["data"]["alerts"]
    assert alerts
    for alert in alerts:
        assert alert["severity"]
        assert alert["module"]
        assert alert["age_label"]
        assert alert["action_label"]


def test_dashboard_market_and_real_badges_are_explicit() -> None:
    dashboard = client.get("/api/ui/dashboard").json()["data"]
    cards = {card["module_id"]: card for card in dashboard["module_cards"]}

    market_status = cards["market_data"]["status_label"].upper()
    assert any(
        label in market_status
        for label in ("LIVE", "REPLAY", "FAKE", "MANUAL", "DISABLED")
    )
    assert cards["real_mode"]["status_label"].upper() != "READY"
    assert "1-LOT" in str(dashboard).upper()
    assert dashboard["safety_summary"]["real_order_execution_allowed"] is False


def test_frontend_is_professional_text_first_control_room() -> None:
    frontend = Path("frontend/index.html").read_text(encoding="utf-8")
    lower = frontend.lower()

    for raw_key in ("grid", "plug", "zap", "pulse", "compass"):
        assert f">{raw_key}<" not in lower
    assert "Connection Workflow" in frontend
    assert "Market Data Source" in frontend
    assert "Why not" in frontend
    assert "CONTROLLED 1-LOT ONLY" in frontend
    assert "localStorage" not in frontend
    assert "sessionStorage" not in frontend

