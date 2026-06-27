from __future__ import annotations

from app.settings import Settings
from backend.core.service_container import ServiceContainer


def test_no_real_trading_expansion_after_devils_audit() -> None:
    settings = Settings()
    status = ServiceContainer(settings).real_mode_service.get_status()

    assert settings.real_trading_enabled is False
    assert settings.real_order_execution_enabled is False
    assert settings.max_lots_per_real_trade == 1
    assert settings.max_active_real_trades == 1
    assert settings.real_entry_order_type == "LIMIT"
    assert settings.real_protective_sl_order_type == "SL"
    assert settings.real_exit_order_type == "LIMIT"
    assert settings.real_product == "NRML"
    assert settings.real_variety == "regular"
    assert status.real_order_allowed is False
    assert status.real_entry_allowed is False

