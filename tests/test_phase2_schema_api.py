from fastapi.testclient import TestClient

from backend.main import app

client = TestClient(app)


def test_schema_api_registry_and_aliases() -> None:
    registry = client.get("/api/schema/registry")
    assert registry.status_code == 200
    assert registry.json()["data"]["schema_version"] == "tradeplus_canonical_v1"
    aliases = client.get("/api/schema/aliases").json()["data"]
    assert "Date".casefold() in [value.casefold() for value in aliases["aliases"]["timestamp"]]


def test_schema_api_detect_and_suggest_mapping() -> None:
    columns = ["Date", "Open", "High", "Low", "Close", "Volume"]
    detected = client.post(
        "/api/schema/detect-file-type",
        json={"columns": columns, "filename": "nifty_candles.csv", "sample_rows": []},
    )
    assert detected.status_code == 200
    assert detected.json()["data"]["file_type"] == "CANDLE_DATA"

    mapped = client.post(
        "/api/schema/suggest-mapping",
        json={"columns": columns, "file_type": "CANDLE_DATA"},
    )
    assert mapped.status_code == 200
    assert mapped.json()["data"]["missing_required_fields"] == []


def test_schema_api_validate_and_normalize_sample() -> None:
    mapping = client.post(
        "/api/schema/suggest-mapping",
        json={
            "columns": ["Date", "Open", "High", "Low", "Close", "Volume"],
            "file_type": "CANDLE_DATA",
        },
    ).json()["data"]
    request = {
        "file_type": "CANDLE_DATA",
        "mapping_profile": mapping,
        "rows": [
            {
                "Date": "2026-06-18T09:15:00+05:30",
                "Open": 100,
                "High": 105,
                "Low": 99,
                "Close": 103,
                "Volume": 1000,
            }
        ],
        "source": "api_test",
        "historical": True,
    }
    validated = client.post("/api/schema/validate-sample", json=request)
    assert validated.status_code == 200
    assert validated.json()["data"]["validation_report"]["status"] == "PASSED"

    normalized = client.post(
        "/api/schema/normalize-sample",
        json={**request, "source_file": "sample.csv"},
    )
    assert normalized.status_code == 200
    assert normalized.json()["data"]["normalized_preview"][0]["close"] == 103.0


def test_no_new_real_order_routes() -> None:
    routes = {
        (method.upper(), path)
        for path, operations in app.openapi()["paths"].items()
        for method in operations
    }
    assert ("POST", "/api/orders/place") not in routes
    assert ("POST", "/api/zerodha/connect") not in routes
