from fastapi.testclient import TestClient

from backend.main import app
from tests.phase8_helpers import context


def test_phase8_status_and_sample_api() -> None:
    client = TestClient(app)
    status = client.get("/api/trade-strategy/status")
    assert status.status_code == 200
    assert status.json()["data"]["real_trading_locked"] is True
    sample = client.post(
        "/api/trade-strategy/evaluate-sample",
        json={"context": context().model_dump(mode="json")},
    )
    assert sample.status_code == 200
    payload = sample.json()["data"]
    assert payload["entry_readiness"] == "READY"
    assert payload["module3_entry_instruction"]["executed"] is False
    assert payload["module3_entry_instruction"]["broker_order_id"] is None


def test_phase8_get_endpoints() -> None:
    client = TestClient(app)
    endpoints = (
        "/api/trade-strategy/decision",
        "/api/trade-strategy/thesis",
        "/api/trade-strategy/entry",
        "/api/trade-strategy/mode-suitability",
        "/api/trade-strategy/trade-quality",
        "/api/trade-strategy/sl-target-plan",
        "/api/trade-strategy/time-stop",
        "/api/trade-strategy/premium-response",
        "/api/trade-strategy/exit",
        "/api/trade-strategy/sl-phase",
        "/api/trade-strategy/mfe-mae",
        "/api/trade-strategy/reentry",
        "/api/trade-strategy/risk-state",
    )
    for endpoint in endpoints:
        assert client.get(endpoint).status_code == 200


def test_phase8_manage_active_trade_api_does_not_execute() -> None:
    client = TestClient(app)
    response = client.post(
        "/api/trade-strategy/manage-active-trade",
        json={
            "active_trade_id": "API_TRADE",
            "side": "CE",
            "selected_mode": "SCALPING",
            "entry_type": "BREAKOUT_ENTRY",
            "entry_price": 100,
            "initial_sl_trigger": 95,
            "initial_sl_limit": 94.9,
            "current_price": 92,
            "best_bid": 91.9,
            "selected_lots": 1,
            "tick_size": 0.05,
            "spread_percent": 0.3,
            "time_in_trade_seconds": 130,
            "premium_stall_count": 3,
            "selected_premium_change_percent": -8,
            "opposite_premium_change_percent": 5,
            "futures_aligned": False,
            "thesis_invalidated": True,
            "data_quality": "GOOD",
        },
    )
    assert response.status_code == 200
    payload = response.json()["data"]
    assert payload["exit_decision"]["exit_required"] is True
    assert payload["module3_instruction"]["executed"] is False
    assert payload["module3_instruction"]["broker_order_id"] is None


def test_health_and_existing_apis_remain_available() -> None:
    client = TestClient(app)
    assert client.get("/health").json()["phase"] == 14
    for endpoint in (
        "/api/schema/registry",
        "/api/connection/status",
        "/api/market-data/status",
        "/api/paper/status",
        "/api/backtesting/status",
        "/api/market-behaviour/status",
    ):
        assert client.get(endpoint).status_code == 200


def test_post_trade_review_api() -> None:
    client = TestClient(app)
    response = client.post(
        "/api/trade-strategy/post-trade-review",
        json={
            "trade_result": {
                "trade_id": "API_REVIEW",
                "mode": "PAPER",
                "side": "CE",
                "tradingsymbol": "NIFTY26JUN25000CE",
                "entry_type": "BREAKOUT_ENTRY",
                "trade_thesis": "Bullish OR continuation",
                "initial_sl_trigger": 95,
                "exit_reason": "TIME_STOP_EXIT",
                "net_pnl": 50,
                "sample_quality": "VALID",
            }
        },
    )
    assert response.status_code == 200
    assert response.json()["data"]["trade_id"] == "API_REVIEW"
