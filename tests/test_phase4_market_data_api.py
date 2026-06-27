from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.main import app
from tests.phase4_helpers import phase4_services


@pytest.fixture
def phase4_client(tmp_path: Path):
    original_connection = app.state.services.connection_service
    original_market = app.state.services.market_data_service
    connection, market = phase4_services(tmp_path)
    app.state.services.connection_service = connection
    app.state.services.market_data_service = market
    try:
        with TestClient(app) as client:
            yield client
    finally:
        app.state.services.connection_service = original_connection
        app.state.services.market_data_service = original_market


def test_market_data_replay_api_pipeline(phase4_client: TestClient) -> None:
    status = phase4_client.get("/api/market-data/status").json()
    assert status["data"]["source_mode"] == "DISABLED"
    assert status["data"]["new_entries_blocked"] is True

    registered = phase4_client.post(
        "/api/market-data/subscriptions/register",
        json={
            "instrument_token": 1001,
            "tradingsymbol": "NIFTY26JUNFUT",
            "exchange": "NFO",
            "segment": "NFO-FUT",
            "instrument_type": "FUT",
            "role": "NIFTY_FUTURES_PRIMARY",
        },
    )
    assert registered.json()["data"]["mode"] == "quote"
    assert phase4_client.post("/api/market-data/replay/start").json()["success"] is True
    injected = phase4_client.post(
        "/api/market-data/replay/tick",
        json={
            "instrument_token": 1001,
            "last_price": 25000,
            "volume_traded": 1000,
            "oi": 5000,
        },
    )
    assert injected.json()["data"]["accepted"] == 1
    ticks = phase4_client.get("/api/market-data/latest-ticks").json()["data"]
    assert ticks[0]["source_mode"] == "FAKE_REPLAY"
    candles = phase4_client.get(
        "/api/market-data/candles",
        params={"instrument_token": 1001, "timeframe": "1m"},
    ).json()["data"]
    assert candles[0]["close"] == 25000
    health = phase4_client.get("/api/data-health").json()
    assert health["success"] is True
    assert health["data"]["readiness"]["can_use_for_real_trading"] is False


def test_phase_regressions_and_execution_locks(phase4_client: TestClient) -> None:
    assert phase4_client.get("/api/status").json()["data"]["phase"] == 14
    assert phase4_client.get("/api/schema/registry").status_code == 200
    assert phase4_client.get("/api/connection/status").status_code == 200
    snapshot = phase4_client.get("/api/status").json()["data"]
    assert snapshot["broker_execution"]["real_order_allowed"] is False
    assert snapshot["market_behaviour"]["trade_permission"] == "NO_TRADE"
    assert snapshot["trade_strategy"]["entry_readiness"] == "NOT_READY"
