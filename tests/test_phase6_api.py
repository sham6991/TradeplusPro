from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.main import app
from tests.phase6_helpers import BASE_TIME, candle, phase6_services


@pytest.fixture
def phase6_client(tmp_path: Path):
    services = app.state.services
    old = services.backtesting_service
    backtest, _ = phase6_services(tmp_path)
    services.backtesting_service = backtest
    try:
        with TestClient(app) as client:
            yield client
    finally:
        services.backtesting_service = old


def dataset_payload(dataset_id: str, role: str, symbol: str) -> dict[str, object]:
    records = [
        candle(0, symbol=symbol).model_dump(mode="json"),
        candle(1, symbol=symbol).model_dump(mode="json"),
        candle(
            2,
            symbol=symbol,
            open_price=105,
            high=112,
            low=104,
            close=110,
        ).model_dump(mode="json"),
    ]
    return {
        "dataset_id": dataset_id,
        "file_name": f"{dataset_id}.csv",
        "instrument_role": role,
        "tradingsymbol": symbol,
        "exchange": "NFO",
        "segment": "NFO-OPT",
        "instrument_type": "CE",
        "instrument_token": 2002,
        "records": records,
        "lot_size": 75,
        "tick_size": 0.05,
    }


def test_backtesting_status_adapters_and_dataset_api(phase6_client: TestClient) -> None:
    status = phase6_client.get("/api/backtesting/status").json()
    assert status["success"] is True
    assert status["data"]["real_trading_locked"] is True
    adapters = phase6_client.get("/api/backtesting/adapters").json()["data"]
    assert any(item["type"] == "FIXTURE_TEST_ONLY" for item in adapters)
    registered = phase6_client.post(
        "/api/backtesting/datasets/register",
        json=dataset_payload("ce-api", "SELECTED_CE_EXECUTION", "NIFTY26JAN25000CE"),
    ).json()
    assert registered["success"] is True
    assert len(phase6_client.get("/api/backtesting/datasets").json()["data"]) == 1


def test_backtest_run_results_and_export_api(phase6_client: TestClient) -> None:
    phase6_client.post(
        "/api/backtesting/datasets/register",
        json=dataset_payload("ce-api", "SELECTED_CE_EXECUTION", "NIFTY26JAN25000CE"),
    )
    preview = phase6_client.post(
        "/api/backtesting/alignment/preview", json={"dataset_ids": ["ce-api"]}
    ).json()
    assert preview["success"] is True
    run = phase6_client.post(
        "/api/backtesting/run",
        json={
            "dataset_ids": ["ce-api"],
            "strategy_adapter": "FIXTURE_TEST_ONLY",
            "selected_ce_contract": "NIFTY26JAN25000CE",
            "fixture_signals": [
                {
                    "timestamp": BASE_TIME.isoformat(),
                    "side": "CE",
                    "entry_limit_price": 100,
                    "sl_trigger_price": 84,
                    "sl_limit_price": 83.5,
                    "target_limit_price": 110,
                }
            ],
        },
    ).json()
    assert run["success"] is True
    backtest_id = run["data"]["session"]["backtest_id"]
    for suffix in (
        "",
        "/trades",
        "/orders",
        "/equity-curve",
        "/skipped-setups",
        "/missed-trades",
        "/assumptions",
        "/reliability",
    ):
        assert (
            phase6_client.get(f"/api/backtesting/runs/{backtest_id}{suffix}").json()["success"]
            is True
        )
    exported = phase6_client.post(f"/api/backtesting/runs/{backtest_id}/export").json()
    assert exported["success"] is True
    assert phase6_client.get("/health").json()["phase"] == 14
    assert phase6_client.get("/api/paper/status").status_code == 200
    assert phase6_client.get("/api/market-data/status").status_code == 200
    assert phase6_client.get("/api/connection/status").status_code == 200
    assert phase6_client.get("/api/schema/registry").status_code == 200
