from app.settings import Settings
from backend.core.audit import AuditService
from backend.core.service_container import ServiceContainer


def test_settings_safe_defaults() -> None:
    settings = Settings()
    assert settings.real_trading_enabled is False
    assert settings.allow_market_orders is False
    assert settings.allow_sl_m_orders is False
    assert settings.allow_mis_orders is False
    assert settings.allow_cover_orders is False
    assert settings.allow_bracket_orders is False
    assert settings.disable_protective_sl is False
    assert settings.disable_schema_validation is False
    assert settings.dangerous_settings_hidden_by_default is True


def test_locked_module_defaults() -> None:
    container = ServiceContainer(Settings())
    matrix = container.connection_service.get_permission_matrix()
    assert matrix.zerodha_connected is False
    assert matrix.session_valid is False
    assert matrix.real_order_allowed is False
    assert matrix.real_order_block_reason

    behaviour = container.market_behaviour_service.get_current_decision()
    assert behaviour.trade_permission.value == "NO_TRADE"
    assert behaviour.preferred_side.value == "NONE"
    assert behaviour.final_confidence_score == 0

    strategy = container.trade_strategy_service.get_current_decision()
    assert strategy.entry_readiness.value == "NOT_READY"
    assert strategy.entry_urgency.value == "WAIT"

    execution = container.broker_execution_service.get_execution_state()
    assert execution.real_order_allowed is False
    assert execution.active_trade_exists is False
    assert execution.pending_order_exists is False


def test_order_attempt_is_rejected_not_stubbed_success() -> None:
    result = ServiceContainer(Settings()).broker_execution_service.reject_order_attempt("test")
    assert result.success is False
    assert result.error_code == "PHASE_2_LOCKED"


def test_audit_service_rejects_sensitive_details() -> None:
    audit = AuditService()
    try:
        audit.record_event(
            module="test",
            event_type="BAD",
            message="Do not accept this.",
            details={"access_token": "secret"},
        )
    except ValueError as error:
        assert "Sensitive" in str(error)
    else:
        raise AssertionError("Sensitive audit detail was accepted")
