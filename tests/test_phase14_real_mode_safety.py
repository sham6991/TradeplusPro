from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from app.settings import Settings
from backend.core.service_container import ServiceContainer
from backend.main import app

client = TestClient(app)


def test_phase14_defaults_keep_real_trading_locked_and_one_lot_only() -> None:
    settings = Settings()

    assert settings.real_trading_enabled is False
    assert settings.real_order_execution_enabled is False
    assert settings.real_controlled_1_lot_policy_enabled is True
    assert settings.max_lots_per_real_trade == 1
    assert settings.max_active_real_trades == 1
    assert settings.real_entry_order_type == "LIMIT"
    assert settings.real_exit_order_type == "LIMIT"
    assert settings.real_protective_sl_order_type == "SL"
    assert settings.real_product == "NRML"
    assert settings.protective_sl_required_after_fill is True
    assert settings.dry_run_order_validation_enabled is True
    assert settings.reconciliation_required_on_startup is True
    assert settings.real_mode_unlock_expires_on_restart is True
    assert settings.live_ops_enabled is True
    assert settings.allow_real_expansion_phase13 is False


def test_phase14_real_status_and_readiness_are_locked_by_default() -> None:
    status = client.get("/api/real-mode/status").json()["data"]
    readiness = client.get("/api/real-mode/readiness").json()["data"]
    ui = client.get("/api/ui/real-mode-readiness").json()["data"]

    assert status["real_order_allowed"] is False
    assert status["real_entry_allowed"] is False
    assert status["real_controlled_1_lot_enabled"] is True
    assert readiness["ready_for_real_controlled_1_lot"] is False
    assert ui["locked"] is True
    assert ui["real_order_execution_allowed"] is False


def test_phase14_production_snapshot_disallows_expansion() -> None:
    snapshot = ServiceContainer(Settings()).get_app_snapshot()

    assert snapshot.phase == 14
    assert snapshot.real_mode_limitation == "CONTROLLED_1_LOT_ONLY"
    assert snapshot.max_real_lots == 1
    assert snapshot.real_expansion_allowed is False
    assert snapshot.real_trading_enabled is False


def test_tests_do_not_make_unmocked_kite_real_order_calls() -> None:
    combined = "\n".join(
        path.read_text(encoding="utf-8").lower()
        for root in (Path("app"), Path("backend"))
        for path in root.rglob("*.py")
    )

    assert "kiteconnect(" not in combined
    assert "kite.place_order" not in combined
    assert "kite.modify_order" not in combined
    assert "kite.cancel_order" not in combined
    assert "https://api.kite.trade/orders" not in combined
