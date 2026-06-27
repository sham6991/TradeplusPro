"""Safe Phase 3 connection/session/instrument APIs."""

from fastapi import APIRouter, Query

from backend.api.dependencies import ServiceContainerDependency
from backend.contracts.connection import SaveCredentialsRequest
from backend.core.responses import ApiResponse
from backend.modules.connection.exceptions import ConnectionUnavailableError

router = APIRouter(prefix="/api/connection")


@router.get("/status", response_model=ApiResponse)
def connection_status(container: ServiceContainerDependency) -> ApiResponse:
    status = container.connection_service.manager.get_connection_status()
    return ApiResponse(
        success=True,
        message="Zerodha connection status.",
        data=status.model_dump(mode="json"),
        warnings=status.warnings,
    )


@router.post("/credentials", response_model=ApiResponse)
def save_credentials(
    request: SaveCredentialsRequest, container: ServiceContainerDependency
) -> ApiResponse:
    status = container.connection_service.manager.save_credentials(
        request.api_key,
        request.api_secret,
        save_credentials=request.save_credentials,
    )
    return ApiResponse(
        success=True,
        message="Credentials accepted by the local backend.",
        data={"credentials": status.credentials.model_dump(mode="json")},
        warnings=[status.credentials.warning] if status.credentials.warning else [],
    )


@router.delete("/credentials", response_model=ApiResponse)
def clear_credentials(container: ServiceContainerDependency) -> ApiResponse:
    status = container.connection_service.manager.clear_credentials()
    return ApiResponse(
        success=True,
        message="Credentials and local session cleared.",
        data={"credentials": status.credentials.model_dump(mode="json")},
    )


@router.post("/login-url", response_model=ApiResponse)
def login_url(container: ServiceContainerDependency) -> ApiResponse:
    try:
        result = container.connection_service.manager.generate_login_url()
    except ConnectionUnavailableError as error:
        return ApiResponse(
            success=False,
            error_code="CONNECTION_NOT_CONFIGURED",
            message=str(error),
        )
    return ApiResponse(
        success=True,
        message=result.message,
        data=result.model_dump(mode="json"),
    )


@router.post("/validate-session", response_model=ApiResponse)
def validate_session(container: ServiceContainerDependency) -> ApiResponse:
    result = container.connection_service.manager.validate_session()
    return ApiResponse(
        success=result.success,
        error_code=None if result.success else "SESSION_INVALID",
        message="Session is valid." if result.success else "Session validation failed.",
        data=result.model_dump(mode="json"),
    )


@router.post("/logout", response_model=ApiResponse)
def logout(container: ServiceContainerDependency) -> ApiResponse:
    status = container.connection_service.manager.logout()
    return ApiResponse(
        success=True,
        message="Local Zerodha session cleared.",
        data=status.model_dump(mode="json"),
    )


@router.get("/permissions", response_model=ApiResponse)
def permissions(container: ServiceContainerDependency) -> ApiResponse:
    matrix = container.connection_service.manager.get_permission_matrix()
    return ApiResponse(
        success=True,
        message="Connection permission matrix.",
        data=matrix.model_dump(mode="json"),
        warnings=matrix.warnings,
    )


@router.get("/instruments/status", response_model=ApiResponse)
def instruments_status(container: ServiceContainerDependency) -> ApiResponse:
    status = container.connection_service.manager.instruments.status()
    return ApiResponse(
        success=True,
        message="Instrument master status.",
        data=status.model_dump(mode="json"),
    )


@router.post("/instruments/refresh", response_model=ApiResponse)
def instruments_refresh(container: ServiceContainerDependency) -> ApiResponse:
    try:
        status = container.connection_service.manager.refresh_instruments()
    except ConnectionUnavailableError as error:
        return ApiResponse(
            success=False,
            error_code="INSTRUMENT_MASTER_REFRESH_FAILED",
            message=str(error),
        )
    return ApiResponse(
        success=True,
        message="Instrument master refreshed.",
        data=status.model_dump(mode="json"),
    )


@router.get("/instruments/lookup", response_model=ApiResponse)
def instrument_lookup(
    container: ServiceContainerDependency,
    tradingsymbol: str = Query(min_length=1, max_length=128),
) -> ApiResponse:
    instrument = container.connection_service.manager.lookup_instrument_by_symbol(tradingsymbol)
    return ApiResponse(
        success=instrument is not None,
        error_code=None if instrument else "INSTRUMENT_MASTER_NOT_LOADED",
        message="Instrument found." if instrument else "Instrument not found in local cache.",
        data=instrument.model_dump(mode="json") if instrument else None,
    )


@router.get("/instruments/lookup-token", response_model=ApiResponse)
def instrument_lookup_token(
    container: ServiceContainerDependency,
    instrument_token: int = Query(gt=0),
) -> ApiResponse:
    instrument = container.connection_service.manager.lookup_instrument_by_token(instrument_token)
    return ApiResponse(
        success=instrument is not None,
        error_code=None if instrument else "INSTRUMENT_MASTER_NOT_LOADED",
        message="Instrument found." if instrument else "Instrument not found in local cache.",
        data=instrument.model_dump(mode="json") if instrument else None,
    )


@router.get("/static-ip/status", response_model=ApiResponse)
def static_ip_status(container: ServiceContainerDependency) -> ApiResponse:
    status = container.connection_service.manager.static_ip.status()
    return ApiResponse(
        success=True,
        message="Static IP readiness is advisory in Phase 3.",
        data={"status": status.value, "real_order_allowed": False},
        warnings=["This app cannot verify the Zerodha developer-console IP configuration."],
    )
