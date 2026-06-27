"""Application status snapshot endpoint."""

from fastapi import APIRouter

from backend.api.dependencies import ServiceContainerDependency
from backend.core.responses import ApiResponse

router = APIRouter(prefix="/api")


@router.get("/status", response_model=ApiResponse)
def get_status(container: ServiceContainerDependency) -> ApiResponse:
    return ApiResponse(
        success=True,
        message="Phase 14 release-candidate application snapshot.",
        data=container.get_app_snapshot().model_dump(mode="json"),
    )
