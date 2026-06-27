"""Phase 3 safety posture endpoint."""

from fastapi import APIRouter

from backend.api.dependencies import ServiceContainerDependency
from backend.core.responses import ApiResponse
from backend.core.safety import build_safety_snapshot

router = APIRouter(prefix="/api")


@router.get("/safety", response_model=ApiResponse)
def get_safety(container: ServiceContainerDependency) -> ApiResponse:
    safety = build_safety_snapshot(container.settings)
    return ApiResponse(
        success=True,
        message="Phase 3 safety controls are active.",
        data=safety.model_dump(mode="json"),
    )
