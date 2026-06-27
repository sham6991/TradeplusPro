"""Combined Phase 4 data-health dashboard APIs."""

from fastapi import APIRouter

from backend.api.dependencies import ServiceContainerDependency
from backend.core.responses import ApiResponse

router = APIRouter(prefix="/api/data-health")


@router.get("", response_model=ApiResponse)
def data_health(container: ServiceContainerDependency) -> ApiResponse:
    snapshot = container.market_data_service.manager.data_health()
    return ApiResponse(
        success=True,
        message="Combined connection, subscription, tick, candle, and readiness health.",
        data=snapshot.model_dump(mode="json"),
        warnings=snapshot.readiness.warnings,
    )


@router.get("/instruments", response_model=ApiResponse)
def instrument_health(container: ServiceContainerDependency) -> ApiResponse:
    items = container.market_data_service.manager.instrument_health()
    return ApiResponse(
        success=True,
        message="Table-friendly instrument data health.",
        data=[item.model_dump(mode="json") for item in items],
    )
