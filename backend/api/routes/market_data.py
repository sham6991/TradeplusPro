"""Phase 4 market-data control and observation APIs."""

from fastapi import APIRouter, Query

from backend.api.dependencies import ServiceContainerDependency
from backend.contracts.market_data import ReplayTickRequest
from backend.contracts.subscriptions import (
    RegisterSubscriptionRequest,
    UnregisterSubscriptionRequest,
)
from backend.core.responses import ApiResponse
from backend.modules.market_data.exceptions import MarketDataUnavailableError

router = APIRouter(prefix="/api/market-data")


@router.get("/status", response_model=ApiResponse)
def status(container: ServiceContainerDependency) -> ApiResponse:
    snapshot = container.market_data_service.manager.get_status()
    return ApiResponse(
        success=True,
        message="Phase 4 market-data status.",
        data=snapshot.model_dump(mode="json"),
        warnings=snapshot.block_reasons,
    )


@router.get("/subscriptions", response_model=ApiResponse)
def subscriptions(container: ServiceContainerDependency) -> ApiResponse:
    records = container.market_data_service.manager.subscriptions.list_subscriptions()
    return ApiResponse(
        success=True,
        message="Explicit market-data subscriptions.",
        data=[record.model_dump(mode="json") for record in records],
    )


@router.post("/subscriptions/register", response_model=ApiResponse)
def register_subscription(
    request: RegisterSubscriptionRequest,
    container: ServiceContainerDependency,
) -> ApiResponse:
    try:
        record = container.market_data_service.manager.register_subscription(request)
    except (MarketDataUnavailableError, ValueError) as error:
        return ApiResponse(
            success=False,
            error_code="SUBSCRIPTION_BLOCKED",
            message=str(error),
        )
    return ApiResponse(
        success=True,
        message="Subscription registered; no strike scanning or trading action occurred.",
        data=record.model_dump(mode="json"),
    )


@router.post("/subscriptions/unregister", response_model=ApiResponse)
def unregister_subscription(
    request: UnregisterSubscriptionRequest,
    container: ServiceContainerDependency,
) -> ApiResponse:
    try:
        record = container.market_data_service.manager.unregister_subscription(
            request.instrument_token
        )
    except (KeyError, ValueError) as error:
        return ApiResponse(
            success=False,
            error_code="SUBSCRIPTION_UNREGISTER_FAILED",
            message=str(error),
        )
    return ApiResponse(
        success=True,
        message="Subscription marked unsubscribed.",
        data=record.model_dump(mode="json"),
    )


@router.post("/subscriptions/apply", response_model=ApiResponse)
def apply_subscriptions(container: ServiceContainerDependency) -> ApiResponse:
    try:
        applied = container.market_data_service.manager.apply_subscriptions()
    except MarketDataUnavailableError as error:
        return ApiResponse(
            success=False,
            error_code="LIVE_MARKET_DATA_UNAVAILABLE",
            message=str(error),
        )
    return ApiResponse(
        success=True,
        message="Subscriptions and modes applied through Module 7.",
        data=applied,
    )


@router.post("/live/start", response_model=ApiResponse)
def start_live(container: ServiceContainerDependency) -> ApiResponse:
    try:
        snapshot = container.market_data_service.manager.start_live()
    except MarketDataUnavailableError as error:
        return ApiResponse(
            success=False,
            error_code="LIVE_MARKET_DATA_UNAVAILABLE",
            message=str(error),
        )
    return ApiResponse(
        success=True,
        message="Live WebSocket connection requested through Module 7.",
        data=snapshot.model_dump(mode="json"),
    )


@router.post("/live/stop", response_model=ApiResponse)
def stop_live(container: ServiceContainerDependency) -> ApiResponse:
    container.market_data_service.manager.stop()
    return ApiResponse(success=True, message="Market-data source stopped.")


@router.get("/latest-ticks", response_model=ApiResponse)
def latest_ticks(container: ServiceContainerDependency) -> ApiResponse:
    return ApiResponse(
        success=True,
        message="Latest canonical ticks; this is newest state, not queue history.",
        data=container.market_data_service.manager.latest_ticks.snapshot(),
    )


@router.get("/latest-ticks/{instrument_token}", response_model=ApiResponse)
def latest_tick(instrument_token: int, container: ServiceContainerDependency) -> ApiResponse:
    tick = container.market_data_service.manager.latest_ticks.get_latest_tick(instrument_token)
    return ApiResponse(
        success=tick is not None,
        error_code=None if tick else "TICK_NOT_AVAILABLE",
        message="Latest tick found." if tick else "No latest tick for this token.",
        data=tick.model_dump(mode="json") if tick else None,
    )


@router.get("/candles", response_model=ApiResponse)
def candles(
    container: ServiceContainerDependency,
    instrument_token: int = Query(gt=0),
    timeframe: str = Query(pattern="^(1m|3m)$"),
    limit: int = Query(default=100, ge=1, le=500),
) -> ApiResponse:
    records = container.market_data_service.manager.candles.get_candles(
        instrument_token, timeframe, limit
    )
    return ApiResponse(
        success=True,
        message="Canonical in-memory candles.",
        data=[record.model_dump(mode="json") for record in records],
    )


@router.get("/quality", response_model=ApiResponse)
def quality(container: ServiceContainerDependency) -> ApiResponse:
    health = container.market_data_service.manager.instrument_health()
    return ApiResponse(
        success=True,
        message="Per-instrument data quality.",
        data=[item.model_dump(mode="json") for item in health],
    )


@router.get("/freshness", response_model=ApiResponse)
def freshness(container: ServiceContainerDependency) -> ApiResponse:
    snapshot = container.market_data_service.manager.get_status().freshness_summary
    return ApiResponse(
        success=True,
        message="Instrument-aware freshness summary.",
        data=snapshot.model_dump(mode="json"),
    )


@router.get("/latency", response_model=ApiResponse)
def latency(container: ServiceContainerDependency) -> ApiResponse:
    snapshot = container.market_data_service.manager.latency.snapshot()
    return ApiResponse(
        success=True,
        message="Market-data latency metrics.",
        data=snapshot.model_dump(mode="json"),
    )


@router.get("/backlog", response_model=ApiResponse)
def backlog(container: ServiceContainerDependency) -> ApiResponse:
    snapshot = container.market_data_service.manager.backlog.snapshot()
    return ApiResponse(
        success=True,
        message="Bounded queue backlog state.",
        data=snapshot.model_dump(mode="json"),
    )


@router.post("/replay/start", response_model=ApiResponse)
def replay_start(container: ServiceContainerDependency) -> ApiResponse:
    try:
        snapshot = container.market_data_service.manager.start_replay()
    except MarketDataUnavailableError as error:
        return ApiResponse(
            success=False,
            error_code="REPLAY_NOT_ALLOWED",
            message=str(error),
        )
    return ApiResponse(
        success=True,
        message="Fake replay source started; it cannot trigger trades.",
        data=snapshot.model_dump(mode="json"),
    )


@router.post("/replay/stop", response_model=ApiResponse)
def replay_stop(container: ServiceContainerDependency) -> ApiResponse:
    snapshot = container.market_data_service.manager.stop_replay()
    return ApiResponse(
        success=True,
        message="Fake replay source stopped.",
        data=snapshot.model_dump(mode="json"),
    )


@router.post("/replay/tick", response_model=ApiResponse)
def replay_tick(
    request: ReplayTickRequest,
    container: ServiceContainerDependency,
) -> ApiResponse:
    try:
        accepted = container.market_data_service.manager.inject_replay_tick(request)
    except (RuntimeError, MarketDataUnavailableError) as error:
        return ApiResponse(
            success=False,
            error_code="REPLAY_NOT_RUNNING",
            message=str(error),
        )
    return ApiResponse(
        success=accepted > 0,
        error_code=None if accepted else "REPLAY_TICK_NOT_SUBSCRIBED",
        message=(
            "Fake tick accepted into the canonical pipeline."
            if accepted
            else "No explicit subscription matched the fake tick."
        ),
        data={"accepted": accepted},
        warnings=["FAKE_REPLAY is not live Zerodha market data."],
    )
