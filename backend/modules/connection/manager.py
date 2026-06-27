"""Central owner of Zerodha credentials, session, clients, permissions, and instruments."""

from __future__ import annotations

import secrets
from collections.abc import Mapping
from contextlib import suppress
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from app.settings import Settings
from backend.contracts.connection import (
    CallbackResult,
    ConnectionPermissionMatrix,
    ConnectionSessionState,
    ConnectionStatus,
    LoginUrlResult,
    MaskedUserProfile,
    TokenExchangeResult,
)
from backend.contracts.market_data import CanonicalInstrument
from backend.core.audit import AuditService
from backend.core.masking import mask_api_key, redact_sensitive_dict
from backend.core.security import EncryptedJsonStore, SecretProtector
from backend.core.time_utils import utc_now
from backend.modules.connection.adapters import (
    RealZerodhaClientAdapter,
    ZerodhaClientAdapter,
)
from backend.modules.connection.capability import capability_flags
from backend.modules.connection.client_factory import ZerodhaClientFactory
from backend.modules.connection.credentials import CredentialVault, credential_paths
from backend.modules.connection.exceptions import ConnectionUnavailableError
from backend.modules.connection.instruments import InstrumentMasterService
from backend.modules.connection.session import SessionStateMachine
from backend.modules.connection.static_ip import StaticIpReadiness


class ZerodhaConnectionManager:
    def __init__(
        self,
        settings: Settings,
        audit_service: AuditService,
        protector: SecretProtector,
        *,
        adapter: ZerodhaClientAdapter | None = None,
        project_root: Path | None = None,
    ) -> None:
        self.settings = settings
        self.audit = audit_service
        self.project_root = project_root or Path(__file__).resolve().parents[3]
        credential_path, session_path = credential_paths(self.project_root)
        self.vault = CredentialVault(
            EncryptedJsonStore(credential_path, protector),
            EncryptedJsonStore(session_path, protector),
        )
        self.adapter = adapter or RealZerodhaClientAdapter()
        self.clients = ZerodhaClientFactory(self.adapter)
        self.instruments = InstrumentMasterService(
            self.project_root / settings.instrument_master_cache_folder
        )
        self.machine = SessionStateMachine(ConnectionSessionState.NOT_CONFIGURED)
        self.profile: MaskedUserProfile | None = None
        self.session_valid = False
        self.last_validated_at: datetime | None = None
        self.last_error: str | None = None
        self._pending_state: str | None = None
        self._pending_state_expires_at: datetime | None = None
        self.static_ip = StaticIpReadiness(
            required=settings.require_static_ip_for_real_orders,
            manually_confirmed=settings.static_ip_status_manual_confirmation,
        )
        self._load_local_state()

    def _load_local_state(self) -> None:
        try:
            self.vault.load()
        except (OSError, ValueError):
            self.last_error = "Local encrypted connection state could not be loaded."
            self.machine = SessionStateMachine(ConnectionSessionState.ERROR)
            return
        if self.vault.api_key and self.vault.api_secret:
            self.machine = SessionStateMachine(ConnectionSessionState.CREDENTIALS_SAVED)
        if self.vault.access_token and self.vault.api_key:
            try:
                self.clients.create(self.vault.api_key, self.vault.access_token)
                self.machine = SessionStateMachine(ConnectionSessionState.CONNECTED)
            except Exception:
                self.vault.clear_session()
                self.clients.clear()
                self.machine = SessionStateMachine(ConnectionSessionState.SESSION_INVALID)

    def save_credentials(
        self, api_key: str, api_secret: str, *, save_credentials: bool
    ) -> ConnectionStatus:
        self.vault.save_credentials(api_key, api_secret, persist=save_credentials)
        self.session_valid = False
        self.clients.clear()
        self.profile = None
        self.machine = SessionStateMachine(ConnectionSessionState.CREDENTIALS_SAVED)
        self._event(
            "CREDENTIALS_SAVED",
            "Zerodha credentials saved securely.",
            {"api_key_masked": mask_api_key(api_key), "persisted": save_credentials},
        )
        return self.get_connection_status()

    def clear_credentials(self) -> ConnectionStatus:
        self.vault.clear_credentials()
        self.clients.clear()
        self.profile = None
        self.session_valid = False
        self.machine = SessionStateMachine(ConnectionSessionState.NOT_CONFIGURED)
        self._event("CREDENTIALS_CLEARED", "Zerodha credentials and session cleared.")
        return self.get_connection_status()

    def generate_login_url(self) -> LoginUrlResult:
        api_key, _ = self._require_credentials()
        state = secrets.token_urlsafe(32)
        expires_at = utc_now() + timedelta(minutes=10)
        login_url = self.adapter.generate_login_url(api_key, state)
        self._pending_state = state
        self._pending_state_expires_at = expires_at
        self.machine.transition(ConnectionSessionState.LOGIN_URL_READY)
        self._event(
            "LOGIN_URL_GENERATED",
            "Zerodha login URL generated.",
            {"api_key_masked": mask_api_key(api_key), "state_required": True},
        )
        return LoginUrlResult(
            login_url=login_url,
            masked_api_key=mask_api_key(api_key),
            expires_at=expires_at,
        )

    def handle_callback(self, query: Mapping[str, str | None]) -> CallbackResult:
        safe_query = redact_sensitive_dict(dict(query))
        self._event("CALLBACK_RECEIVED", "Zerodha callback received.", safe_query)
        if query.get("error") or query.get("error_type"):
            return self._callback_failure(
                str(query.get("error_message") or query.get("error") or "Zerodha login failed.")
            )
        request_token = query.get("request_token")
        if not request_token:
            return self._callback_failure("Callback did not contain a request token.")
        if not self._valid_state(query.get("state")):
            return self._callback_failure("Callback state validation failed.")
        self.machine.transition(ConnectionSessionState.CALLBACK_RECEIVED)
        return self.exchange_request_token(request_token)

    def exchange_request_token(self, request_token: str) -> CallbackResult:
        api_key, api_secret = self._require_credentials()
        self.machine.transition(ConnectionSessionState.TOKEN_EXCHANGE_IN_PROGRESS)
        self._event("TOKEN_EXCHANGE_STARTED", "Zerodha token exchange started.")
        try:
            exchange = self.adapter.exchange_request_token(api_key, api_secret, request_token)
            self.vault.save_session(exchange.access_token, exchange.public_token)
            self.clients.create(api_key, exchange.access_token)
            self.machine.transition(ConnectionSessionState.CONNECTED)
            self._event("TOKEN_EXCHANGE_SUCCEEDED", "Zerodha token exchange succeeded.")
            validation = self.validate_session()
            if validation.success:
                return CallbackResult(
                    success=True,
                    state=self.machine.state,
                    message=(
                        "Tradeplus Pro Zerodha connection successful. You can return to the app."
                    ),
                )
            return CallbackResult(
                success=False,
                state=self.machine.state,
                message=validation.error_message or "Session validation failed.",
            )
        except Exception as error:
            self.vault.clear_session()
            self.clients.clear()
            self.last_error = self._safe_error(error)
            self.machine = SessionStateMachine(ConnectionSessionState.ERROR)
            self._event(
                "TOKEN_EXCHANGE_FAILED",
                "Zerodha token exchange failed.",
                {"error": self.last_error},
            )
            return CallbackResult(
                success=False,
                state=self.machine.state,
                message=self.last_error,
            )
        finally:
            self._pending_state = None
            self._pending_state_expires_at = None

    def validate_session(self) -> TokenExchangeResult:
        if not self.vault.api_key or not self.vault.access_token:
            self._invalidate(ConnectionSessionState.SESSION_INVALID, "No access token available.")
            return TokenExchangeResult(success=False, error_message="No access token available.")
        try:
            profile = self.adapter.validate_session(self.vault.api_key, self.vault.access_token)
            self.profile = self._masked_profile(profile)
            self.session_valid = True
            self.last_validated_at = utc_now()
            if self.machine.state is not ConnectionSessionState.CONNECTED:
                self.machine = SessionStateMachine(ConnectionSessionState.CONNECTED)
            self.machine.transition(ConnectionSessionState.SESSION_VALID)
            self.last_error = None
            self._event(
                "SESSION_VALIDATED",
                "Zerodha session validated.",
                {"user_id": self.profile.user_id},
            )
            return TokenExchangeResult(
                success=True,
                access_token_present=True,
                public_token_present=bool(self.vault.public_token),
                user_id=self.profile.user_id,
                user_name=self.profile.user_name,
                email_present=self.profile.email_present,
                login_time=self.profile.login_time,
                exchanges=self.profile.exchanges,
                products=self.profile.products,
                order_types=self.profile.order_types,
                broker=self.profile.broker,
                raw_response_redacted=redact_sensitive_dict(profile),
            )
        except Exception as error:
            state = (
                ConnectionSessionState.SESSION_EXPIRED
                if "token" in str(error).casefold()
                else ConnectionSessionState.SESSION_INVALID
            )
            self._invalidate(state, self._safe_error(error))
            return TokenExchangeResult(success=False, error_message=self.last_error)

    def logout(self, *, clear_credentials: bool = False) -> ConnectionStatus:
        if self.vault.api_key and self.vault.access_token:
            with suppress(Exception):
                self.adapter.invalidate_session(self.vault.api_key, self.vault.access_token)
        self.vault.clear_session()
        self.clients.clear()
        self.profile = None
        self.session_valid = False
        if clear_credentials:
            self.vault.clear_credentials()
            self.machine = SessionStateMachine(ConnectionSessionState.NOT_CONFIGURED)
        else:
            self.machine = SessionStateMachine(ConnectionSessionState.LOGGED_OUT)
        self._event("LOGOUT_COMPLETED", "Zerodha local session cleared.")
        return self.get_connection_status()

    def refresh_instruments(self, exchange: str | None = None) -> Any:
        if not self.session_valid or not self.vault.api_key or not self.vault.access_token:
            raise ConnectionUnavailableError("Valid Zerodha session required")
        self.instruments.mark_loading()
        self._event(
            "INSTRUMENT_MASTER_REFRESH_STARTED",
            "Instrument master refresh started.",
        )
        try:
            rows = self.adapter.fetch_instruments(
                self.vault.api_key, self.vault.access_token, exchange
            )
            status = self.instruments.replace(rows)
            self._event(
                "INSTRUMENT_MASTER_REFRESH_SUCCEEDED",
                "Instrument master refresh succeeded.",
                {"row_count": status.row_count, "exchanges": status.exchanges},
            )
            return status
        except Exception as error:
            message = self._safe_error(error)
            self.instruments.mark_failed(message)
            self._event(
                "INSTRUMENT_MASTER_REFRESH_FAILED",
                "Instrument master refresh failed.",
                {"error": message},
            )
            raise ConnectionUnavailableError(message) from error

    def lookup_instrument_by_symbol(self, tradingsymbol: str) -> CanonicalInstrument | None:
        return self.instruments.lookup_symbol(tradingsymbol)

    def lookup_instrument_by_token(self, instrument_token: int) -> CanonicalInstrument | None:
        return self.instruments.lookup_token(instrument_token)

    def get_rest_client(self) -> object:
        return self.clients.get_rest_client(session_valid=self.session_valid)

    def get_ticker_client(self) -> object:
        return self.clients.get_ticker_client(session_valid=self.session_valid)

    def get_permission_matrix(self) -> ConnectionPermissionMatrix:
        client_status = self.clients.status(self.machine.state)
        instrument_status = self.instruments.status()
        capabilities = capability_flags(self.session_valid)
        blocking = [
            "Real order placement locked until broker execution safety phase.",
        ]
        if not self.session_valid:
            blocking.append("Valid Zerodha session required for broker data capabilities.")
        if not instrument_status.fresh:
            blocking.append("Fresh instrument master required for paper/real capabilities.")
        return ConnectionPermissionMatrix(
            connection_state=self.machine.state,
            zerodha_configured=self.vault.status().configured,
            zerodha_connected=self.vault.access_token is not None,
            session_valid=self.session_valid,
            user_id=self.profile.user_id if self.profile else None,
            instrument_master_available=instrument_status.row_count > 0,
            instrument_master_fresh=instrument_status.fresh,
            websocket_available=client_status.ticker_client_available,
            historical_fetch_allowed=self.session_valid and capabilities.can_fetch_historical,
            paper_live_allowed=(
                self.session_valid
                and instrument_status.fresh
                and client_status.ticker_client_available
            ),
            paper_replay_allowed=(
                self.settings.paper_replay_mode_enabled and not self.settings.real_trading_enabled
            ),
            backtest_csv_allowed=True,
            backtest_zerodha_historical_allowed=(
                self.session_valid
                and capabilities.can_fetch_historical
                and instrument_status.row_count > 0
            ),
            dry_run_order_validation_allowed=True,
            dry_run_margin_check_allowed=False,
            real_order_allowed=False,
            rest_client_available=client_status.rest_client_available,
            ticker_client_available=client_status.ticker_client_available,
            credentials_saved=self.vault.persisted,
            static_ip_status=self.static_ip.status(),
            capability_flags=capabilities,
            blocking_reasons=blocking,
            warnings=[
                "Ticker availability means Module 7 can connect; it does not prove subscription "
                "or fresh market-data readiness."
            ],
            last_validated_at=self.last_validated_at,
        )

    def get_connection_status(self) -> ConnectionStatus:
        permissions = self.get_permission_matrix()
        return ConnectionStatus(
            connection_state=self.machine.state,
            credentials=self.vault.status(),
            session_valid=self.session_valid,
            profile=self.profile,
            client_status=self.clients.status(self.machine.state),
            instrument_master=self.instruments.status(),
            static_ip_status=self.static_ip.status(),
            permission_matrix=permissions,
            warnings=permissions.warnings,
            last_error=self.last_error,
        )

    def _valid_state(self, supplied: str | None) -> bool:
        return bool(
            supplied
            and self._pending_state
            and secrets.compare_digest(supplied, self._pending_state)
            and self._pending_state_expires_at
            and utc_now() <= self._pending_state_expires_at
        )

    def _callback_failure(self, message: str) -> CallbackResult:
        self.last_error = message
        self.machine = SessionStateMachine(ConnectionSessionState.ERROR)
        self._event("CALLBACK_FAILED", "Zerodha callback failed.", {"error": message})
        return CallbackResult(success=False, state=self.machine.state, message=message)

    def _invalidate(self, state: ConnectionSessionState, message: str) -> None:
        self.vault.clear_session()
        self.clients.clear()
        self.session_valid = False
        self.profile = None
        self.last_error = message
        self.machine = SessionStateMachine(state)
        self._event(state.value, "Zerodha session is not valid.", {"error": message})

    def _require_credentials(self) -> tuple[str, str]:
        if not self.vault.api_key or not self.vault.api_secret:
            raise ConnectionUnavailableError("Zerodha credentials are not configured")
        return self.vault.api_key, self.vault.api_secret

    def _event(
        self,
        event_type: str,
        message: str,
        details: dict[str, object] | None = None,
    ) -> None:
        self.audit.record_event(
            module="connection",
            event_type=event_type,
            message=message,
            details=details,
        )

    @staticmethod
    def _safe_error(error: Exception) -> str:
        return f"{type(error).__name__}: connection operation failed"

    @staticmethod
    def _masked_profile(payload: dict[str, Any]) -> MaskedUserProfile:
        login_time = payload.get("login_time")
        return MaskedUserProfile(
            user_id=str(payload.get("user_id") or "") or None,
            user_name=str(payload.get("user_name") or "") or None,
            broker=str(payload.get("broker") or "") or None,
            email_present=bool(payload.get("email")),
            exchanges=[str(value) for value in payload.get("exchanges", [])],
            products=[str(value) for value in payload.get("products", [])],
            order_types=[str(value) for value in payload.get("order_types", [])],
            login_time=login_time if hasattr(login_time, "tzinfo") else None,
        )
