import pytest
from pydantic import ValidationError

from app.settings import Settings


def test_phase4_market_data_defaults_are_bounded_and_safe() -> None:
    settings = Settings()
    assert settings.websocket_primary_enabled is True
    assert settings.market_data_source_mode == "DISABLED"
    assert settings.selected_option_mode == "full"
    assert settings.candle_queue_max_size == 5000
    assert settings.critical_queue_max_size == 1000
    assert settings.reconnect_enabled is True
    assert settings.replay_mode_enabled_in_development is True
    assert settings.replay_mode_enabled_in_real is False
    assert settings.allow_unbounded_tick_queue is False
    assert settings.allow_live_trading_with_stale_data is False


@pytest.mark.parametrize(
    "key",
    [
        "disable_data_freshness_checks",
        "disable_backlog_blocking",
        "disable_clock_drift_block",
        "allow_unbounded_tick_queue",
        "allow_live_trading_with_stale_data",
        "allow_real_mode_replay_ticks",
        "replay_mode_enabled_in_real",
    ],
)
def test_phase4_dangerous_market_data_settings_are_rejected(key: str) -> None:
    with pytest.raises(ValidationError, match="Phase 6 safety lock"):
        Settings(**{key: True})
