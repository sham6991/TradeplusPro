"""Official, fake, and no-op Zerodha adapter boundaries."""

from __future__ import annotations

import csv
import hashlib
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, timedelta
from io import StringIO
from typing import Any, Protocol
from urllib.parse import quote, urlencode

import requests

from backend.core.masking import redact_sensitive_dict
from backend.core.time_utils import utc_now
from backend.modules.connection.exceptions import ConnectionUnavailableError
from backend.modules.connection.websocket import (
    FakeMarketTickerClient,
    KiteWebSocketClient,
)

KITE_API_ROOT = "https://api.kite.trade"


@dataclass(frozen=True)
class InternalTokenExchange:
    access_token: str
    public_token: str | None
    profile: dict[str, Any]


class ZerodhaClientAdapter(Protocol):
    def generate_login_url(self, api_key: str, state: str) -> str: ...

    def exchange_request_token(
        self, api_key: str, api_secret: str, request_token: str
    ) -> InternalTokenExchange: ...

    def validate_session(self, api_key: str, access_token: str) -> dict[str, Any]: ...

    def fetch_instruments(
        self, api_key: str, access_token: str, exchange: str | None = None
    ) -> list[dict[str, Any]]: ...

    def create_rest_client(self, api_key: str, access_token: str) -> object: ...

    def create_ticker_client(self, api_key: str, access_token: str) -> object: ...

    def invalidate_session(self, api_key: str, access_token: str) -> bool: ...


class KiteRestClient:
    """Small, documented Kite v3 REST client for Phase 3 read/session operations."""

    def __init__(self, api_key: str, access_token: str) -> None:
        self._api_key = api_key
        self._access_token = access_token
        self._session = requests.Session()

    def profile(self) -> dict[str, Any]:
        data = self._json_request("GET", "/user/profile")
        if not isinstance(data, dict):
            raise ConnectionUnavailableError("Kite profile response was invalid")
        return data

    def instruments(self, exchange: str | None = None) -> list[dict[str, Any]]:
        path = "/instruments" if exchange is None else f"/instruments/{exchange}"
        try:
            response = self._session.get(
                f"{KITE_API_ROOT}{path}",
                headers=self._headers(),
                timeout=30,
            )
        except requests.RequestException as error:
            raise ConnectionUnavailableError("Kite instrument request failed") from error
        if not response.ok:
            raise ConnectionUnavailableError(
                f"Kite instrument request failed with HTTP {response.status_code}"
            )
        return [dict(row) for row in csv.DictReader(StringIO(response.text))]

    def invalidate_access_token(self) -> bool:
        self._json_request(
            "DELETE",
            "/session/token",
            data={"api_key": self._api_key, "access_token": self._access_token},
        )
        return True

    def _json_request(
        self,
        method: str,
        path: str,
        *,
        data: Mapping[str, str] | None = None,
    ) -> Any:
        try:
            response = self._session.request(
                method,
                f"{KITE_API_ROOT}{path}",
                headers=self._headers(),
                data=data,
                timeout=15,
            )
            payload = response.json()
        except (requests.RequestException, ValueError) as error:
            raise ConnectionUnavailableError("Kite API request failed") from error
        if not isinstance(payload, dict):
            raise ConnectionUnavailableError("Kite API response was invalid")
        if not response.ok or payload.get("status") != "success":
            error_type = str(payload.get("error_type") or "KiteApiError")
            raise ConnectionUnavailableError(
                f"{error_type}: Kite API request failed with HTTP {response.status_code}"
            )
        return payload.get("data")

    def _headers(self) -> dict[str, str]:
        return {
            "X-Kite-Version": "3",
            "Authorization": f"token {self._api_key}:{self._access_token}",
        }


class RealZerodhaClientAdapter:
    """Kite v3 HTTP adapter restricted to Phase 3 session and read operations."""

    def generate_login_url(self, api_key: str, state: str) -> str:
        redirect_params = urlencode({"state": state})
        query = urlencode(
            {"v": 3, "api_key": api_key, "redirect_params": redirect_params},
            quote_via=quote,
        )
        return f"https://kite.zerodha.com/connect/login?{query}"

    def exchange_request_token(
        self, api_key: str, api_secret: str, request_token: str
    ) -> InternalTokenExchange:
        checksum = hashlib.sha256(f"{api_key}{request_token}{api_secret}".encode()).hexdigest()
        try:
            response = requests.post(
                f"{KITE_API_ROOT}/session/token",
                headers={"X-Kite-Version": "3"},
                data={
                    "api_key": api_key,
                    "request_token": request_token,
                    "checksum": checksum,
                },
                timeout=15,
            )
            payload = response.json()
        except (requests.RequestException, ValueError) as error:
            raise ConnectionUnavailableError("Kite token exchange failed") from error
        if not isinstance(payload, dict):
            raise ConnectionUnavailableError("Kite token exchange response was invalid")
        if not response.ok or payload.get("status") != "success":
            error_type = str(payload.get("error_type") or "TokenException")
            raise ConnectionUnavailableError(
                f"{error_type}: Kite token exchange failed with HTTP {response.status_code}"
            )
        session_data = payload.get("data")
        if not isinstance(session_data, dict) or not session_data.get("access_token"):
            raise ConnectionUnavailableError("Kite token exchange response was invalid")
        return InternalTokenExchange(
            access_token=str(session_data["access_token"]),
            public_token=str(session_data.get("public_token") or "") or None,
            profile=redact_sensitive_dict(dict(session_data)),
        )

    def validate_session(self, api_key: str, access_token: str) -> dict[str, Any]:
        client = self.create_rest_client(api_key, access_token)
        if not isinstance(client, KiteRestClient):
            raise ConnectionUnavailableError("Kite REST client was invalid")
        return client.profile()

    def fetch_instruments(
        self, api_key: str, access_token: str, exchange: str | None = None
    ) -> list[dict[str, Any]]:
        client = self.create_rest_client(api_key, access_token)
        if not isinstance(client, KiteRestClient):
            raise ConnectionUnavailableError("Kite REST client was invalid")
        return client.instruments(exchange)

    def create_rest_client(self, api_key: str, access_token: str) -> object:
        return KiteRestClient(api_key, access_token)

    def create_ticker_client(self, api_key: str, access_token: str) -> object:
        return KiteWebSocketClient(api_key, access_token)

    def invalidate_session(self, api_key: str, access_token: str) -> bool:
        client = self.create_rest_client(api_key, access_token)
        if not isinstance(client, KiteRestClient):
            return False
        return client.invalidate_access_token()


class NoopZerodhaClientAdapter:
    def _blocked(self) -> None:
        raise ConnectionUnavailableError("Zerodha adapter is not configured")

    def generate_login_url(self, api_key: str, state: str) -> str:
        del api_key, state
        self._blocked()
        return ""

    def exchange_request_token(
        self, api_key: str, api_secret: str, request_token: str
    ) -> InternalTokenExchange:
        del api_key, api_secret, request_token
        self._blocked()
        raise AssertionError

    def validate_session(self, api_key: str, access_token: str) -> dict[str, Any]:
        del api_key, access_token
        self._blocked()
        return {}

    def fetch_instruments(
        self, api_key: str, access_token: str, exchange: str | None = None
    ) -> list[dict[str, Any]]:
        del api_key, access_token, exchange
        self._blocked()
        return []

    def create_rest_client(self, api_key: str, access_token: str) -> object:
        del api_key, access_token
        self._blocked()
        raise AssertionError

    def create_ticker_client(self, api_key: str, access_token: str) -> object:
        del api_key, access_token
        self._blocked()
        raise AssertionError

    def invalidate_session(self, api_key: str, access_token: str) -> bool:
        del api_key, access_token
        return False


class FakeZerodhaClientAdapter:
    def __init__(
        self,
        *,
        exchange_succeeds: bool = True,
        validation_succeeds: bool = True,
        instruments_succeed: bool = True,
    ) -> None:
        self.exchange_succeeds = exchange_succeeds
        self.validation_succeeds = validation_succeeds
        self.instruments_succeed = instruments_succeed
        self.fake_access_token = "-".join(("fake", "access", "token", "never", "expose"))

    def generate_login_url(self, api_key: str, state: str) -> str:
        return f"https://kite.zerodha.com/connect/login?v=3&api_key={api_key}&state={state}"

    def exchange_request_token(
        self, api_key: str, api_secret: str, request_token: str
    ) -> InternalTokenExchange:
        del api_key, api_secret
        if not self.exchange_succeeds:
            raise ConnectionUnavailableError("Fake token exchange failed")
        public_token = "-".join(("fake", "public", "token"))
        return InternalTokenExchange(
            access_token=self.fake_access_token,
            public_token=public_token,
            profile=self._profile(),
        )

    def validate_session(self, api_key: str, access_token: str) -> dict[str, Any]:
        del api_key
        if not self.validation_succeeds or access_token != self.fake_access_token:
            raise ConnectionUnavailableError("Fake session invalid")
        return self._profile()

    def fetch_instruments(
        self, api_key: str, access_token: str, exchange: str | None = None
    ) -> list[dict[str, Any]]:
        del api_key, access_token
        if not self.instruments_succeed:
            raise ConnectionUnavailableError("Fake instrument fetch failed")
        rows = self._instruments()
        return [row for row in rows if exchange is None or row["exchange"] == exchange]

    def create_rest_client(self, api_key: str, access_token: str) -> object:
        return {"kind": "fake_rest", "api_key": api_key, "token_present": bool(access_token)}

    def create_ticker_client(self, api_key: str, access_token: str) -> object:
        del api_key, access_token
        return FakeMarketTickerClient()

    def invalidate_session(self, api_key: str, access_token: str) -> bool:
        del api_key, access_token
        return True

    @staticmethod
    def _profile() -> dict[str, Any]:
        return {
            "user_id": "TESTUSER",
            "user_name": "Test User",
            "broker": "ZERODHA_FAKE",
            "email": "test@example.invalid",
            "exchanges": ["NSE", "NFO"],
            "products": ["CNC", "NRML"],
            "order_types": ["LIMIT", "SL"],
            "login_time": utc_now(),
        }

    @staticmethod
    def _instruments() -> list[dict[str, Any]]:
        expiry = date.today() + timedelta(days=30)
        base = {
            "name": "NIFTY",
            "last_price": 0,
            "expiry": expiry,
            "tick_size": 0.05,
            "lot_size": 75,
            "exchange": "NFO",
        }
        return [
            {
                **base,
                "instrument_token": 1000 + 1,
                "exchange_token": 2000 + 1,
                "tradingsymbol": "NIFTY26JUNFUT",
                "strike": 0,
                "instrument_type": "FUT",
                "segment": "NFO-FUT",
            },
            {
                **base,
                "instrument_token": 1000 + 2,
                "exchange_token": 2000 + 2,
                "tradingsymbol": "NIFTY26JUN25000CE",
                "strike": 25000,
                "instrument_type": "CE",
                "segment": "NFO-OPT",
            },
            {
                **base,
                "instrument_token": 1000 + 3,
                "exchange_token": 2000 + 3,
                "tradingsymbol": "NIFTY26JUN25000PE",
                "strike": 25000,
                "instrument_type": "PE",
                "segment": "NFO-OPT",
            },
        ]
