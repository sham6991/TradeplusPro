import hashlib
from typing import Any

import requests

from backend.modules.connection.adapters import (
    KiteRestClient,
    RealZerodhaClientAdapter,
)
from backend.modules.connection.websocket import KiteWebSocketClient


class StubResponse:
    def __init__(
        self,
        *,
        payload: dict[str, Any] | None = None,
        text: str = "",
        status_code: int = 200,
    ) -> None:
        self._payload = payload or {}
        self.text = text
        self.status_code = status_code
        self.ok = 200 <= status_code < 300

    def json(self) -> dict[str, Any]:
        return self._payload


def test_real_adapter_exchange_uses_documented_checksum(
    monkeypatch,
) -> None:
    captured: dict[str, Any] = {}

    def fake_post(url: str, **kwargs: Any) -> StubResponse:
        captured["url"] = url
        captured.update(kwargs)
        return StubResponse(
            payload={
                "status": "success",
                "data": {
                    "access_token": "backend-only-access",
                    "public_token": "backend-only-public",
                },
            }
        )

    monkeypatch.setattr(requests, "post", fake_post)
    result = RealZerodhaClientAdapter().exchange_request_token(
        "api-key", "api-secret", "request-token"
    )
    expected = hashlib.sha256(b"api-keyrequest-tokenapi-secret").hexdigest()
    assert captured["url"] == "https://api.kite.trade/session/token"
    assert captured["headers"] == {"X-Kite-Version": "3"}
    assert captured["data"]["checksum"] == expected
    assert result.access_token == "backend-only-access"


def test_real_rest_client_maps_profile_and_instrument_csv(monkeypatch) -> None:
    def fake_request(_self: requests.Session, method: str, url: str, **kwargs: Any):
        assert method == "GET"
        assert url.endswith("/user/profile")
        assert kwargs["headers"]["Authorization"] == "token api-key:access-token"
        return StubResponse(payload={"status": "success", "data": {"user_id": "AB1234"}})

    csv_text = (
        "instrument_token,exchange_token,tradingsymbol,name,last_price,expiry,strike,"
        "tick_size,lot_size,instrument_type,segment,exchange\n"
        "1001,2001,NIFTY26JUNFUT,NIFTY,0,2026-06-25,0,0.05,75,FUT,NFO-FUT,NFO\n"
    )

    def fake_get(_self: requests.Session, url: str, **kwargs: Any):
        assert url.endswith("/instruments/NFO")
        assert kwargs["headers"]["X-Kite-Version"] == "3"
        return StubResponse(text=csv_text)

    monkeypatch.setattr(requests.Session, "request", fake_request)
    monkeypatch.setattr(requests.Session, "get", fake_get)
    client = KiteRestClient("api-key", "access-token")
    assert client.profile()["user_id"] == "AB1234"
    rows = client.instruments("NFO")
    assert rows[0]["tradingsymbol"] == "NIFTY26JUNFUT"
    assert rows[0]["lot_size"] == "75"


def test_phase4_ticker_client_is_owned_by_connection_adapter() -> None:
    handle = RealZerodhaClientAdapter().create_ticker_client("api-key", "access-token")
    assert isinstance(handle, KiteWebSocketClient)
    assert hasattr(handle, "subscribe")
    assert hasattr(handle, "set_mode")
