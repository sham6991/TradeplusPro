"""Safe Phase 3 connection/session contracts with no raw secrets."""

from datetime import datetime
from enum import StrEnum
from typing import Any

from pydantic import Field

from backend.contracts.common import ContractModel
from backend.contracts.instruments import InstrumentMasterStatus
from backend.core.time_utils import utc_now


class ConnectionSessionState(StrEnum):
    NOT_CONFIGURED = "NOT_CONFIGURED"
    CREDENTIALS_SAVED = "CREDENTIALS_SAVED"
    LOGIN_URL_READY = "LOGIN_URL_READY"
    LOGIN_IN_PROGRESS = "LOGIN_IN_PROGRESS"
    CALLBACK_RECEIVED = "CALLBACK_RECEIVED"
    TOKEN_EXCHANGE_IN_PROGRESS = "TOKEN_EXCHANGE_IN_PROGRESS"  # nosec B105
    CONNECTED = "CONNECTED"
    SESSION_VALID = "SESSION_VALID"
    SESSION_EXPIRED = "SESSION_EXPIRED"
    SESSION_INVALID = "SESSION_INVALID"
    LOGGED_OUT = "LOGGED_OUT"
    ERROR = "ERROR"


class StaticIpStatus(StrEnum):
    STATIC_IP_VERIFIED = "STATIC_IP_VERIFIED"
    STATIC_IP_NOT_CONFIGURED = "STATIC_IP_NOT_CONFIGURED"
    STATIC_IP_UNKNOWN = "STATIC_IP_UNKNOWN"
    STATIC_IP_REQUIRED_FOR_REAL_ORDERS = "STATIC_IP_REQUIRED_FOR_REAL_ORDERS"


class CredentialStorageStatus(StrEnum):
    MEMORY_ONLY = "MEMORY_ONLY"
    ENCRYPTED_LOCAL = "ENCRYPTED_LOCAL"
    NOT_SAVED = "NOT_SAVED"


class CredentialStatus(ContractModel):
    configured: bool = False
    api_key_masked: str | None = None
    api_secret_saved: bool = False
    credentials_storage: CredentialStorageStatus = CredentialStorageStatus.NOT_SAVED
    last_updated_at: datetime | None = None
    warning: str | None = None


class MaskedUserProfile(ContractModel):
    user_id: str | None = None
    user_name: str | None = None
    broker: str | None = None
    email_present: bool = False
    exchanges: list[str] = Field(default_factory=list)
    products: list[str] = Field(default_factory=list)
    order_types: list[str] = Field(default_factory=list)
    login_time: datetime | None = None


class TokenExchangeResult(ContractModel):
    success: bool
    access_token_present: bool = False
    public_token_present: bool = False
    user_id: str | None = None
    user_name: str | None = None
    email_present: bool = False
    login_time: datetime | None = None
    exchanges: list[str] = Field(default_factory=list)
    products: list[str] = Field(default_factory=list)
    order_types: list[str] = Field(default_factory=list)
    broker: str | None = None
    raw_response_redacted: dict[str, Any] = Field(default_factory=dict)
    error_message: str | None = None


class LoginUrlResult(ContractModel):
    login_url: str
    masked_api_key: str
    state_required: bool = True
    expires_at: datetime
    message: str = "Open this URL to authenticate with Zerodha."


class ClientStatus(ContractModel):
    rest_client_available: bool = False
    ticker_client_available: bool = False
    rest_client_reason: str
    ticker_client_reason: str
    created_at: datetime | None = None
    session_state: ConnectionSessionState


class ZerodhaCapabilityFlags(ContractModel):
    can_fetch_profile: bool = False
    can_fetch_margins: bool = False
    can_fetch_instruments: bool = False
    can_fetch_historical: bool = False
    can_use_websocket: bool = False
    can_place_orders: bool = False
    can_modify_orders: bool = False
    can_cancel_orders: bool = False
    can_fetch_positions: bool = False
    can_fetch_orderbook: bool = False


class ConnectionPermissionMatrix(ContractModel):
    phase: int = 14
    connection_state: ConnectionSessionState = ConnectionSessionState.NOT_CONFIGURED
    zerodha_configured: bool = False
    zerodha_connected: bool = False
    session_valid: bool = False
    user_id: str | None = None
    instrument_master_available: bool = False
    instrument_master_fresh: bool = False
    websocket_available: bool = False
    historical_fetch_allowed: bool = False
    paper_live_allowed: bool = False
    paper_replay_allowed: bool = False
    backtest_csv_allowed: bool = True
    backtest_zerodha_historical_allowed: bool = False
    dry_run_order_validation_allowed: bool = True
    dry_run_margin_check_allowed: bool = False
    real_order_allowed: bool = False
    real_order_block_reason: str = (
        "Real order placement requires Phase 12 RealModeService gates."
    )
    real_mode_selected: bool = False
    real_mode_armed: bool = False
    real_unlock_session_active: bool = False
    real_controlled_1_lot_enabled: bool = False
    real_entry_allowed: bool = False
    real_protective_sl_allowed: bool = False
    real_exit_allowed: bool = False
    real_modify_allowed: bool = False
    real_cancel_allowed: bool = False
    real_emergency_exit_allowed: bool = False
    real_order_block_reasons: list[str] = Field(default_factory=list)
    last_real_readiness_check_at: datetime | None = None
    real_readiness_report_id: str | None = None
    rest_client_available: bool = False
    ticker_client_available: bool = False
    credentials_saved: bool = False
    static_ip_status: StaticIpStatus = StaticIpStatus.STATIC_IP_UNKNOWN
    capability_flags: ZerodhaCapabilityFlags = Field(default_factory=ZerodhaCapabilityFlags)
    blocking_reasons: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    last_validated_at: datetime | None = None


class ConnectionStatus(ContractModel):
    phase: int = 14
    connection_state: ConnectionSessionState
    credentials: CredentialStatus
    session_valid: bool
    profile: MaskedUserProfile | None = None
    client_status: ClientStatus
    instrument_master: InstrumentMasterStatus
    static_ip_status: StaticIpStatus
    permission_matrix: ConnectionPermissionMatrix
    warnings: list[str] = Field(default_factory=list)
    last_error: str | None = None
    generated_at: datetime = Field(default_factory=utc_now)


class SaveCredentialsRequest(ContractModel):
    api_key: str = Field(min_length=3, max_length=128)
    api_secret: str = Field(min_length=3, max_length=256)
    save_credentials: bool = False


class CallbackResult(ContractModel):
    success: bool
    state: ConnectionSessionState
    message: str
