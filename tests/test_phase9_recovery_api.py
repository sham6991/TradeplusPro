import pytest
from fastapi.testclient import TestClient

from app.settings import Settings
from backend.contracts.broker_execution import (
    BrokerExecutionMode,
    BrokerOrderRole,
    BrokerSnapshotBundle,
    CanonicalOrder,
    FakeFillRequest,
    LocalOrderStatus,
)
from backend.main import app
from tests.phase9_helpers import phase9_case


def test_reconciliation_manual_intervention_recovery_and_kill_switch() -> None:
    container, _, _, request = phase9_case(
        mode=BrokerExecutionMode.FAKE_BROKER, trade_id="RECOVERY_TRADE"
    )
    service = container.broker_execution_service
    clean = service.reconcile()
    assert clean.blocks_new_entries is False
    entry = service.execute_workflow(request)
    assert entry.broker_order_id
    service.apply_fake_fill(
        FakeFillRequest(
            broker_order_id=entry.broker_order_id,
            filled_quantity=75,
            average_price=101,
        )
    )
    recovery = service.run_crash_recovery()
    assert recovery.emergency_action_required is True
    assert service.kill_switch.state.triggered is True
    with pytest.raises(ValueError):
        service.reset_kill_switch()

    unknown = CanonicalOrder(
        order_id="MANUAL",
        broker_order_id="MANUAL",
        trade_id="MANUAL",
        order_role=BrokerOrderRole.ENTRY.value,
        tradingsymbol="NIFTY26JUN25000CE",
        exchange="NFO",
        transaction_type="BUY",
        order_type="LIMIT",
        product="NRML",
        variety="regular",
        quantity=75,
        price=101,
        status="OPEN",
        local_status=LocalOrderStatus.OPEN,
    )
    report = service.reconcile(BrokerSnapshotBundle(orders=[unknown]))
    assert report.manual_intervention_detected is True
    assert report.blocks_new_entries is True


def test_execution_events_are_redacted() -> None:
    container, _, _, _ = phase9_case()
    event = container.broker_execution_service.events.record(
        "TEST",
        "redaction",
        details={"access_token": "secret", "api_secret": "secret"},
    )
    assert set(event.details.values()) == {"[REDACTED]"}


def test_phase9_status_and_locked_real_api() -> None:
    client = TestClient(app)
    assert client.get("/health").json()["phase"] == 14
    status = client.get("/api/broker-execution/status")
    assert status.status_code == 200
    assert status.json()["data"]["real_order_placement_locked"] is True
    assert client.get("/api/broker-execution/mode").json()["data"]["execution_mode"] == "DRY_RUN"
    real = client.post("/api/broker-execution/real/entry", json={})
    assert real.status_code == 200
    assert real.json()["success"] is False
    assert real.json()["data"]["real_order_sent"] is False
    assert real.json()["data"]["broker_status"] == "REAL_TRADING_LOCKED_PHASE_9"


def test_phase9_observation_and_control_endpoints() -> None:
    client = TestClient(app)
    for endpoint in (
        "/api/broker-execution/orders",
        "/api/broker-execution/trades",
        "/api/broker-execution/events",
        "/api/broker-execution/checklist/latest",
        "/api/broker-execution/reconciliation/latest",
        "/api/broker-execution/manual-intervention/status",
        "/api/broker-execution/kill-switch/status",
    ):
        assert client.get(endpoint).status_code == 200
    assert client.post("/api/broker-execution/reconcile").status_code == 200
    assert client.post("/api/broker-execution/crash-recovery/run").status_code == 200


def test_phase9_safety_settings_cannot_be_weakened() -> None:
    dangerous = (
        {"real_order_execution_enabled": True},
        {"real_order_placement_locked": False},
        {"allow_real_market_order": True},
        {"allow_real_sl_m_order": True},
        {"allow_real_mis_order": True},
        {"allow_duplicate_order": True},
        {"allow_unvalidated_contract": True},
        {"broker_execution_mode": "REAL_ENABLED"},
    )
    for override in dangerous:
        with pytest.raises(ValueError):
            Settings(**override)
