from __future__ import annotations

from collections.abc import Iterator
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from app.settings import Settings
from backend.contracts.broker_execution import BrokerExecutionMode, LocalOrderStatus
from backend.contracts.live_ops import LiveOpsScenario
from backend.contracts.real_mode import (
    REAL_RISK_CONFIRMATION_PHRASE,
    RealGateAction,
    RealOrderActionRequest,
    RealReadinessRunRequest,
    RealRiskConfirmationRequest,
)
from backend.core.service_container import ServiceContainer
from backend.core.time_utils import utc_now
from backend.main import app
from backend.modules.real_mode.service import RealModeService

CE = "NIFTYMOCK25000CE"
PE = "NIFTYMOCK25000PE"


def _container() -> ServiceContainer:
    return ServiceContainer(Settings())


def _confirm_request(phrase: str = REAL_RISK_CONFIRMATION_PHRASE) -> RealRiskConfirmationRequest:
    return RealRiskConfirmationRequest(
        confirmation_phrase=phrase,
        selected_lots_confirmed=True,
        selected_contracts_confirmed=True,
        protective_sl_required_confirmed=True,
        no_market_order_confirmed=True,
        risk_disclosure_accepted=True,
    )


def _readiness_request(**updates: object) -> RealReadinessRunRequest:
    payload: dict[str, object] = {
        "mocked_all_gates_pass": True,
        "selected_ce_contract": CE,
        "selected_pe_contract": PE,
        "selected_lots": 1,
        "lot_size": 75,
        "tick_size": 0.05,
    }
    payload.update(updates)
    return RealReadinessRunRequest.model_validate(payload)


def _order_request(**updates: object) -> RealOrderActionRequest:
    payload: dict[str, object] = {
        "tradingsymbol": CE,
        "selected_side": "CE",
        "lots": 1,
        "lot_size": 75,
        "price": 101.05,
        "order_type": "LIMIT",
        "product": "NRML",
        "variety": "regular",
        "exchange": "NFO",
    }
    payload.update(updates)
    return RealOrderActionRequest.model_validate(payload)


def _armed_service() -> RealModeService:
    container = _container()
    healthy = LiveOpsScenario(mock_healthy=True)
    container.live_ops_service.run_day_start_checklist(healthy)
    container.live_ops_service.run_pre_market_checklist(healthy)
    container.live_ops_service.get_production_readiness_score(healthy)
    service = container.real_mode_service
    assert service.confirm_risk(_confirm_request()).accepted is True
    readiness = service.run_readiness(_readiness_request())
    assert readiness.ready_for_real_controlled_1_lot is True
    service.arm()
    assert service.get_status().real_order_allowed is True
    return service


def _request_with_token(
    service: RealModeService, action: RealGateAction, request: RealOrderActionRequest
) -> RealOrderActionRequest:
    token = service.require_fresh_gate_token(action, request)
    return request.model_copy(update={"gate_token_id": token.gate_token_id})


@pytest.fixture
def isolated_client() -> Iterator[tuple[TestClient, ServiceContainer]]:
    container = _container()
    with TestClient(app) as client:
        previous = app.state.services
        app.state.services = container
        try:
            yield client, container
        finally:
            app.state.services = previous


def test_phase12_defaults_locked_and_not_static_boolean_permission() -> None:
    container = _container()
    status = container.real_mode_service.get_status()

    assert container.get_app_snapshot().phase == 14
    assert container.settings.real_trading_enabled is False
    assert container.settings.real_order_execution_enabled is False
    assert container.settings.real_controlled_1_lot_policy_enabled is True
    assert status.real_order_allowed is False
    assert "Active session-scoped real unlock" in status.real_order_block_reason


def test_exact_real_money_confirmation_required() -> None:
    service = _container().real_mode_service

    rejected = service.confirm_risk(_confirm_request("I accept real money risk"))
    assert rejected.accepted is False
    assert any("Exact phrase" in error for error in rejected.errors)

    accepted = service.confirm_risk(_confirm_request())
    assert accepted.accepted is True


def test_final_readiness_blocks_until_all_required_gates_pass() -> None:
    container = _container()
    service = container.real_mode_service
    blocked = service.run_readiness(RealReadinessRunRequest())

    assert blocked.ready_for_real_controlled_1_lot is False
    assert blocked.real_order_allowed is False
    assert blocked.failed_count > 0
    assert "Exact backend risk confirmation is required." in blocked.block_reasons

    service.confirm_risk(_confirm_request())
    healthy = LiveOpsScenario(mock_healthy=True)
    container.live_ops_service.run_day_start_checklist(healthy)
    container.live_ops_service.run_pre_market_checklist(healthy)
    container.live_ops_service.get_production_readiness_score(healthy)
    ready = service.run_readiness(_readiness_request())
    assert ready.ready_for_real_controlled_1_lot is True


def test_arming_is_session_scoped_and_restart_locked() -> None:
    service = _armed_service()
    session = service.get_unlock_session()
    assert session is not None
    assert service.get_status().real_unlock_session_active is True

    restarted = _container().real_mode_service
    assert restarted.get_status().real_order_allowed is False
    assert restarted.get_unlock_session() is None


def test_fresh_gate_token_is_required_single_use_and_expires() -> None:
    service = _armed_service()
    request = _order_request()

    with pytest.raises(ValueError, match="Fresh real execution gate token"):
        service.place_entry(request)

    token = service.require_fresh_gate_token(RealGateAction.ENTRY, request)
    service._gate_tokens[token.gate_token_id] = token.model_copy(  # noqa: SLF001
        update={"consumed": True}
    )
    with pytest.raises(ValueError, match="already consumed"):
        service.place_entry(request.model_copy(update={"gate_token_id": token.gate_token_id}))

    token = service.require_fresh_gate_token(RealGateAction.ENTRY, request)
    token_request = request.model_copy(update={"gate_token_id": token.gate_token_id})
    result = service.place_entry(token_request)
    assert result.accepted_by_adapter is True

    fresh = service.require_fresh_gate_token(
        RealGateAction.PROTECTIVE_SL,
        _order_request(order_type="SL", trigger_price=99.0),
    )
    service._gate_tokens[fresh.gate_token_id] = fresh.model_copy(  # noqa: SLF001 - expiry safety regression
        update={"expires_at": utc_now() - timedelta(seconds=1)}
    )
    with pytest.raises(ValueError, match="expired"):
        service.place_protective_sl(
            _order_request(
                gate_token_id=fresh.gate_token_id,
                order_type="SL",
                trigger_price=99.0,
            )
        )


@pytest.mark.parametrize(
    ("updates", "fragment"),
    [
        ({"lots": 2}, "More than one lot"),
        ({"tradingsymbol": "NIFTYMOCK26000CE"}, "Unselected/random contract"),
        ({"order_type": "MARKET"}, "BUY LIMIT"),
        ({"order_type": "SL-M"}, "BUY LIMIT"),
        ({"product": "MIS"}, "NRML"),
        ({"variety": "co"}, "regular"),
        ({"exchange": "BFO"}, "NFO"),
    ],
)
def test_real_entry_policy_blocks_dangerous_shapes(
    updates: dict[str, object], fragment: str
) -> None:
    service = _armed_service()
    with pytest.raises(ValueError, match=fragment):
        service.require_fresh_gate_token(RealGateAction.ENTRY, _order_request(**updates))


def test_entry_ack_is_not_fill_then_protective_sl_activates_trade() -> None:
    service = _armed_service()

    entry_request = _request_with_token(service, RealGateAction.ENTRY, _order_request())
    entry = service.place_entry(entry_request)
    assert entry.execution_mode is BrokerExecutionMode.REAL_ENABLED
    assert entry.real_order_sent is True
    assert entry.broker_status == "ACKNOWLEDGED_NOT_FILLED"
    assert entry.filled_quantity == 0
    assert service.get_status().active_real_trade_exists is False

    sl_request = _order_request(order_type="SL", price=99.0, trigger_price=99.5)
    sl = service.place_protective_sl(
        _request_with_token(service, RealGateAction.PROTECTIVE_SL, sl_request)
    )
    assert sl.accepted_by_adapter is True
    status = service.get_status()
    assert status.active_real_trade_exists is True
    assert status.protective_sl_confirmed is True


def test_exit_and_emergency_exit_are_sell_limit_only() -> None:
    service = _armed_service()
    service.place_entry(_request_with_token(service, RealGateAction.ENTRY, _order_request()))
    service.place_protective_sl(
        _request_with_token(
            service,
            RealGateAction.PROTECTIVE_SL,
            _order_request(order_type="SL", price=99.0, trigger_price=99.5),
        )
    )

    with pytest.raises(ValueError, match="SELL LIMIT"):
        service.require_fresh_gate_token(
            RealGateAction.EXIT, _order_request(order_type="MARKET")
        )

    exit_result = service.place_exit(
        _request_with_token(service, RealGateAction.EXIT, _order_request(price=102.0))
    )
    assert exit_result.accepted_by_adapter is True
    assert service.get_status().active_real_trade_exists is False

    service = _armed_service()
    service.place_entry(_request_with_token(service, RealGateAction.ENTRY, _order_request()))
    service.place_protective_sl(
        _request_with_token(
            service,
            RealGateAction.PROTECTIVE_SL,
            _order_request(order_type="SL", price=99.0, trigger_price=99.5),
        )
    )
    emergency = service.place_emergency_exit(
        _request_with_token(
            service,
            RealGateAction.EMERGENCY_EXIT,
            _order_request(price=98.0),
        )
    )
    assert emergency.accepted_by_adapter is True


def test_modify_cancel_reconciliation_incident_and_export_are_guarded() -> None:
    service = _armed_service()
    entry = service.place_entry(
        _request_with_token(service, RealGateAction.ENTRY, _order_request())
    )
    assert entry.broker_order_id

    modify_request = _order_request(broker_order_id=entry.broker_order_id, price=101.25)
    modified = service.modify(_request_with_token(service, RealGateAction.MODIFY, modify_request))
    assert modified.accepted_by_adapter is True

    cancel_request = _order_request(broker_order_id=entry.broker_order_id)
    cancelled = service.cancel(_request_with_token(service, RealGateAction.CANCEL, cancel_request))
    assert cancelled.local_order_status is LocalOrderStatus.CANCELLED

    service = _armed_service()
    mismatch = service.reconcile(mismatch=True)
    assert mismatch["status"] == "MISMATCH"
    assert service.get_status().real_order_allowed is False
    assert service.list_incidents()

    export = service.export()
    serialized = export.model_dump_json().lower()
    assert export.secrets_excluded is True
    assert "access_token" not in serialized
    assert "api_secret" not in serialized


def test_real_mode_api_surfaces_controlled_unlock_and_ui_readiness(
    isolated_client: tuple[TestClient, ServiceContainer],
) -> None:
    client, _ = isolated_client
    healthy = LiveOpsScenario(mock_healthy=True).model_dump(mode="json")

    assert client.get("/api/real-mode/status").json()["data"]["real_order_allowed"] is False
    assert client.post("/api/live-ops/day-start/run", json=healthy).json()["success"] is True
    assert client.post("/api/live-ops/pre-market/run", json=healthy).json()["success"] is True
    assert client.get("/api/live-ops/production-readiness").json()["data"][
        "ready_for_controlled_1_lot"
    ] is True

    confirm = client.post(
        "/api/real-mode/confirm-risk", json=_confirm_request().model_dump(mode="json")
    ).json()
    assert confirm["success"] is True

    readiness = client.post(
        "/api/real-mode/readiness/run",
        json=_readiness_request().model_dump(mode="json"),
    ).json()
    assert readiness["data"]["ready_for_real_controlled_1_lot"] is True

    armed = client.post("/api/real-mode/arm").json()
    assert armed["success"] is True

    status = client.get("/api/real-mode/status").json()["data"]
    assert status["real_order_allowed"] is True
    assert status["real_entry_allowed"] is True

    ui = client.get("/api/ui/real-mode-readiness").json()["data"]
    assert ui["locked"] is False
    assert ui["real_order_execution_allowed"] is True

    gate = client.post(
        "/api/real-mode/gate-token/ENTRY",
        json=_order_request().model_dump(mode="json"),
    ).json()
    entry_request = _order_request(gate_token_id=gate["data"]["gate_token_id"])
    entry = client.post("/api/real-mode/entry", json=entry_request.model_dump(mode="json")).json()
    assert entry["success"] is True
    assert entry["data"]["broker_status"] == "ACKNOWLEDGED_NOT_FILLED"
