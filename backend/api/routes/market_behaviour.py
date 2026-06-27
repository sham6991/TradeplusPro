"""Phase 7 Market Behaviour permission-only APIs."""

from fastapi import APIRouter

from backend.api.dependencies import ServiceContainerDependency
from backend.contracts.market_context import MarketBehaviourSampleRequest
from backend.core.responses import ApiResponse

router = APIRouter(prefix="/api/market-behaviour")


def _ok(message: str, data: object = None) -> ApiResponse:
    return ApiResponse(
        success=True,
        message=f"PERMISSION ONLY: {message}",
        data=data,
        warnings=["This module cannot create entries, stops, targets, quantities, or orders."],
    )


def _blocked(error: ValueError) -> ApiResponse:
    return ApiResponse(
        success=False,
        error_code="MARKET_BEHAVIOUR_ACTION_BLOCKED",
        message=f"PERMISSION ONLY: {error}",
    )


@router.get("/status", response_model=ApiResponse)
def status(container: ServiceContainerDependency) -> ApiResponse:
    result = container.market_behaviour_service.get_status()
    return _ok(result.message, result.model_dump(mode="json"))


@router.get("/decision", response_model=ApiResponse)
def decision(container: ServiceContainerDependency) -> ApiResponse:
    result = container.market_behaviour_service.get_current_decision()
    return _ok("Latest market permission.", result.model_dump(mode="json"))


@router.post("/evaluate", response_model=ApiResponse)
def evaluate(container: ServiceContainerDependency) -> ApiResponse:
    try:
        result = container.market_behaviour_service.evaluate_current()
    except ValueError as error:
        return _blocked(error)
    return _ok("Current canonical market context evaluated.", result.model_dump(mode="json"))


@router.post("/evaluate-sample", response_model=ApiResponse)
def evaluate_sample(
    request: MarketBehaviourSampleRequest,
    container: ServiceContainerDependency,
) -> ApiResponse:
    try:
        result = container.market_behaviour_service.evaluate_sample(request)
    except ValueError as error:
        return _blocked(error)
    payload = result.model_dump(mode="json")
    payload["reasoning_snapshot"] = (
        container.market_behaviour_service.get_latest_reasoning().model_dump(mode="json")
    )
    return _ok("Development sample evaluated.", payload)


@router.get("/reasoning", response_model=ApiResponse)
def reasoning(container: ServiceContainerDependency) -> ApiResponse:
    result = container.market_behaviour_service.get_latest_reasoning()
    return _ok("Latest explainability snapshot.", result.model_dump(mode="json"))


@router.get("/context", response_model=ApiResponse)
def context(container: ServiceContainerDependency) -> ApiResponse:
    result = container.market_behaviour_service.get_latest_context()
    return _ok("Latest canonical market context.", result.model_dump(mode="json"))


@router.get("/playbooks", response_model=ApiResponse)
def playbooks(container: ServiceContainerDependency) -> ApiResponse:
    return _ok(
        "Supported permission playbooks.",
        container.market_behaviour_service.list_playbooks(),
    )


@router.get("/regime", response_model=ApiResponse)
def regime(container: ServiceContainerDependency) -> ApiResponse:
    return _ok(
        "Latest market regime.",
        container.market_behaviour_service.get_current_regime(),
    )


@router.get("/bias", response_model=ApiResponse)
def bias(container: ServiceContainerDependency) -> ApiResponse:
    return _ok(
        "Latest directional bias.",
        container.market_behaviour_service.get_current_bias(),
    )


@router.get("/filters", response_model=ApiResponse)
def filters(container: ServiceContainerDependency) -> ApiResponse:
    return _ok(
        "Latest safety-filter evidence.",
        container.market_behaviour_service.get_active_filters(),
    )
