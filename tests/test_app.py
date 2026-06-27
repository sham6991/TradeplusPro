from fastapi.testclient import TestClient

from backend.main import app

client = TestClient(app)


def test_health_endpoint_current_phase() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "app": "Tradeplus Pro",
        "app_name": "Tradeplus Pro",
        "phase": 14,
        "version": "0.14.0-rc1",
        "mode": "DRY_RUN",
        "real_trading_enabled": False,
    }


def test_placeholder_frontend_loads() -> None:
    response = client.get("/")
    assert response.status_code == 200
    assert "Tradeplus Pro" in response.text
    assert "CONTROLLED 1-LOT ONLY" in response.text
