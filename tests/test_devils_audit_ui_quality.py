from __future__ import annotations

from pathlib import Path

from tools.devils_audit import RAW_ICON_KEYS, ui_audit


def test_ui_audit_required_control_room_sections_pass() -> None:
    result = ui_audit()

    assert result["summary"]["CRITICAL"] == 0
    assert result["summary"]["HIGH"] == 0
    assert all(row["loads"] for row in result["routes"])


def test_frontend_has_no_raw_icon_keys_or_trading_logic() -> None:
    frontend = Path("frontend/index.html").read_text(encoding="utf-8").lower()

    for key in RAW_ICON_KEYS:
        assert f">{key}<" not in frontend
    assert "/api/real-mode/entry" not in frontend
    assert "/api/broker-execution/real/entry" not in frontend
    assert "place_order" not in frontend
    assert "Connection Workflow Status" in Path("frontend/index.html").read_text(encoding="utf-8")
    assert "Recent Events" in Path("frontend/index.html").read_text(encoding="utf-8")

