from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.main import app
from tests.phase5_helpers import phase5_services


@pytest.fixture
def phase5_client(tmp_path: Path):
    services = app.state.services
    old = (
        services.connection_service,
        services.market_data_service,
        services.paper_broker_service,
    )
    connection, market, paper = phase5_services(tmp_path)
    services.connection_service = connection
    services.market_data_service = market
    services.paper_broker_service = paper
    try:
        with TestClient(app) as client:
            yield client
    finally:
        (
            services.connection_service,
            services.market_data_service,
            services.paper_broker_service,
        ) = old


def test_paper_account_status_ledger_and_readiness_api(
    phase5_client: TestClient,
) -> None:
    status = phase5_client.get("/api/paper/status").json()
    assert status["success"] is True
    assert status["data"]["real_broker_calls_allowed"] is False
    reset = phase5_client.post(
        "/api/paper/account/reset",
        json={
            "initial_balance": 100000,
            "reason": "API paper session",
            "confirmation": True,
        },
    ).json()
    assert reset["success"] is True
    assert reset["data"]["mode"] == "PAPER"
    assert phase5_client.get("/api/paper/account").json()["data"]["current_balance"] == 100000
    assert len(phase5_client.get("/api/paper/ledger").json()["data"]) == 2
    readiness = phase5_client.get("/api/paper/real-readiness").json()
    assert readiness["data"]["mode"] == "PAPER"


def test_paper_submit_reject_modify_cancel_and_fill_check_api(
    phase5_client: TestClient,
) -> None:
    phase5_client.post(
        "/api/paper/account/reset",
        json={
            "initial_balance": 100000,
            "reason": "API order session",
            "confirmation": True,
        },
    )
    payload = {
        "order_role": "ENTRY",
        "tradingsymbol": "NIFTY26JUN25000CE",
        "instrument_token": 1002,
        "instrument_type": "CE",
        "side": "CE",
        "transaction_type": "BUY",
        "order_type": "LIMIT",
        "quantity": 75,
        "price": 100,
        "protective_sl_trigger_price": 84,
        "protective_sl_limit_price": 83.5,
    }
    rejected = phase5_client.post("/api/paper/orders/submit", json=payload).json()
    assert rejected["data"]["status"] == "PAPER_ORDER_REJECTED"
    assert rejected["data"]["rejection_category"] == "MARKET_DATA_UNAVAILABLE"
    simulated = phase5_client.post(
        "/api/paper/simulate/fill-check",
        json={
            "order": payload,
            "tick": {
                "instrument_token": 1002,
                "tradingsymbol": "NIFTY26JUN25000CE",
                "exchange": "NFO",
                "last_price": 100,
                "quality_score": 95,
                "source_mode": "MANUAL_TEST",
            },
        },
    ).json()
    assert simulated["success"] is True
    assert simulated["data"]["mode"] == "PAPER"


def test_paper_export_and_existing_module_apis(phase5_client: TestClient) -> None:
    phase5_client.post(
        "/api/paper/account/reset",
        json={
            "initial_balance": 100000,
            "reason": "Export API session",
            "confirmation": True,
        },
    )
    exported = phase5_client.post("/api/paper/reports/export", json={}).json()
    assert exported["success"] is True
    assert phase5_client.get("/health").json()["phase"] == 14
    assert phase5_client.get("/api/market-data/status").status_code == 200
    assert phase5_client.get("/api/connection/status").status_code == 200
    assert phase5_client.get("/api/schema/registry").status_code == 200
    assert phase5_client.get("/api/status").json()["data"]["real_trading_enabled"] is False
