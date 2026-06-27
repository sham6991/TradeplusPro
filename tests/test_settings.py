import pytest
from pydantic import ValidationError

from app.settings import Settings, get_settings


def test_configuration_loads_without_secrets() -> None:
    settings = Settings()
    assert settings.app_name == "Tradeplus Pro"
    assert settings.local_server_host == "127.0.0.1"
    assert settings.local_server_port == 8000


def test_dangerous_defaults_are_disabled() -> None:
    settings = Settings()
    assert settings.real_trading_enabled is False
    assert settings.allow_market_orders is False
    assert settings.allow_sl_m_orders is False
    assert settings.allow_mis_orders is False
    assert settings.allow_cover_orders is False
    assert settings.allow_bracket_orders is False
    assert settings.allow_multiple_active_trades is False
    assert settings.disable_protective_sl is False
    assert settings.disable_schema_validation is False
    assert settings.disable_dry_run_validation is False


def test_governance_defaults_are_enabled() -> None:
    settings = Settings()
    assert settings.dry_run_enabled is True
    assert settings.single_local_server_enabled is True
    assert settings.single_instance_lock_enabled is True
    assert settings.canonical_schema_required is True
    assert settings.dangerous_settings_hidden_by_default is True


@pytest.mark.parametrize(
    "unsafe_setting",
    [
        "real_trading_enabled",
        "paper_trading_enabled",
        "backtest_enabled",
        "allow_market_orders",
        "allow_sl_m_orders",
        "allow_mis_orders",
        "allow_cover_orders",
        "allow_bracket_orders",
        "allow_multiple_active_trades",
        "disable_protective_sl",
        "disable_schema_validation",
        "disable_dry_run_validation",
    ],
)
def test_phase6_rejects_unsafe_settings(unsafe_setting: str) -> None:
    with pytest.raises(ValidationError, match="Phase 6 safety lock"):
        Settings(**{unsafe_setting: True})


@pytest.mark.parametrize(
    "required_guard",
    [
        "dry_run_enabled",
        "single_local_server_enabled",
        "single_instance_lock_enabled",
        "canonical_schema_required",
        "dangerous_settings_hidden_by_default",
    ],
)
def test_phase6_rejects_disabled_safety_guards(required_guard: str) -> None:
    with pytest.raises(ValidationError, match="Phase 6 safety lock"):
        Settings(**{required_guard: False})


def test_phase2_rejects_non_local_host() -> None:
    with pytest.raises(ValidationError, match="must remain 127.0.0.1"):
        Settings(local_server_host="0.0.0.0")


def test_environment_cannot_unlock_real_mode(monkeypatch: pytest.MonkeyPatch) -> None:
    get_settings.cache_clear()
    monkeypatch.setenv("REAL_TRADING_ENABLED", "true")
    with pytest.raises(ValidationError, match="real_trading_enabled"):
        get_settings()
    get_settings.cache_clear()


def test_phase2_schema_settings_are_safe() -> None:
    settings = Settings()
    assert settings.schema_validation_required is True
    assert settings.global_canonical_schema_enabled is True
    assert settings.block_real_trading_on_schema_mismatch is True
    assert settings.block_paper_trading_on_critical_schema_mismatch is True
    assert settings.block_backtest_on_missing_required_fields is True
    assert settings.mapping_high_confidence_threshold == 90
    assert settings.mapping_medium_confidence_threshold == 70
    assert settings.use_uploaded_indicators is False
    assert settings.recalculate_indicators_internally is True
    assert settings.default_market_timezone == "Asia/Kolkata"
    assert settings.allow_forward_fill_execution_data is False
