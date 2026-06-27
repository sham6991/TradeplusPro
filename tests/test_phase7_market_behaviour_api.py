from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.main import app
from tests.test_phase7_market_behaviour import _request, _service


@pytest.fixture
def phase7_client(tmp_path: Path):
    services = app.state.services
    old = services.market_behaviour_service
    services.market_behaviour_service = _service(tmp_path)
    with TestClient(app) as client:
        yield client
    services.market_behaviour_service = old


def test_phase7_status_and_catalog_are_permission_only(
    phase7_client: TestClient,
) -> None:
    status = phase7_client.get("/api/market-behaviour/status").json()
    assert status["success"] is True
    assert status["data"]["order_actions_available"] is False
    assert status["data"]["real_trading_locked"] is True
    assert status["message"].startswith("PERMISSION ONLY:")

    playbooks = phase7_client.get("/api/market-behaviour/playbooks").json()
    assert len(playbooks["data"]) >= 8
    assert all("Permission only" in item["module_boundary"] for item in playbooks["data"])


def test_phase7_sample_decision_reasoning_context_and_filters(
    phase7_client: TestClient,
) -> None:
    evaluated = phase7_client.post(
        "/api/market-behaviour/evaluate-sample",
        json=_request().model_dump(mode="json"),
    ).json()
    assert evaluated["success"] is True
    assert evaluated["data"]["trade_permission"] == "READY_CE"
    assert evaluated["data"]["reasoning_snapshot"]["permission"] == "READY_CE"

    decision = phase7_client.get("/api/market-behaviour/decision").json()["data"]
    reasoning = phase7_client.get("/api/market-behaviour/reasoning").json()["data"]
    context = phase7_client.get("/api/market-behaviour/context").json()["data"]
    regime = phase7_client.get("/api/market-behaviour/regime").json()["data"]
    bias = phase7_client.get("/api/market-behaviour/bias").json()["data"]
    filters = phase7_client.get("/api/market-behaviour/filters").json()["data"]

    assert decision["trade_permission"] == "READY_CE"
    assert reasoning["permission"] == "READY_CE"
    assert context["source_mode"] == "MANUAL_TEST"
    assert regime["market_regime"] == "BREAKOUT"
    assert bias["bias_direction"] == "CE"
    assert set(filters) == {
        "data_gate",
        "premarket",
        "event_risk",
        "expiry_theta",
        "trap",
        "no_chase",
        "confidence_caps",
    }


def test_phase7_current_evaluation_and_existing_apis_remain_safe(
    phase7_client: TestClient,
) -> None:
    evaluated = phase7_client.post("/api/market-behaviour/evaluate").json()
    assert evaluated["success"] is True
    assert evaluated["data"]["trade_permission"] == "NO_TRADE"
    assert phase7_client.get("/health").json()["phase"] == 14
    assert phase7_client.get("/health").json()["real_trading_enabled"] is False
    for endpoint in (
        "/api/paper/status",
        "/api/backtesting/status",
        "/api/market-data/status",
        "/api/connection/status",
        "/api/schema/registry",
    ):
        assert phase7_client.get(endpoint).status_code == 200
