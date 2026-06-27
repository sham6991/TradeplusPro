"""Creates authenticated REST/ticker objects without connecting the ticker."""

from datetime import datetime

from backend.contracts.connection import ClientStatus, ConnectionSessionState
from backend.core.time_utils import utc_now
from backend.modules.connection.adapters import ZerodhaClientAdapter
from backend.modules.connection.exceptions import ConnectionUnavailableError


class ZerodhaClientFactory:
    def __init__(self, adapter: ZerodhaClientAdapter) -> None:
        self.adapter = adapter
        self.rest_client: object | None = None
        self.ticker_client: object | None = None
        self.created_at: datetime | None = None

    def create(self, api_key: str, access_token: str) -> None:
        self.rest_client = self.adapter.create_rest_client(api_key, access_token)
        self.ticker_client = self.adapter.create_ticker_client(api_key, access_token)
        self.created_at = utc_now()

    def clear(self) -> None:
        self.rest_client = None
        self.ticker_client = None
        self.created_at = None

    def get_rest_client(self, *, session_valid: bool) -> object:
        if not session_valid or self.rest_client is None:
            raise ConnectionUnavailableError("REST client unavailable: session is not valid")
        return self.rest_client

    def get_ticker_client(self, *, session_valid: bool) -> object:
        if not session_valid or self.ticker_client is None:
            raise ConnectionUnavailableError("Ticker client unavailable: session is not valid")
        return self.ticker_client

    def status(self, session_state: ConnectionSessionState) -> ClientStatus:
        return ClientStatus(
            rest_client_available=self.rest_client is not None,
            ticker_client_available=self.ticker_client is not None,
            rest_client_reason=(
                "Authenticated REST client is ready."
                if self.rest_client is not None
                else "Valid session required."
            ),
            ticker_client_reason=(
                "Module 7 WebSocket client is prepared; connection/subscriptions are separate."
                if self.ticker_client is not None
                else "Valid session required."
            ),
            created_at=self.created_at,
            session_state=session_state,
        )
