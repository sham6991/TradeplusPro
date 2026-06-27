"""Module status endpoint."""

from fastapi import APIRouter

from backend.api.dependencies import ServiceContainerDependency
from backend.core.responses import ApiResponse

router = APIRouter(prefix="/api/modules")


@router.get("/status", response_model=ApiResponse)
def get_modules_status(container: ServiceContainerDependency) -> ApiResponse:
    return ApiResponse(
        success=True,
        message="Phase 3 module statuses.",
        data=container.get_module_statuses(),
    )
