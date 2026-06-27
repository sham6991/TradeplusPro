"""Minimal unauthenticated local health endpoint."""

from fastapi import APIRouter

from backend.api.dependencies import ServiceContainerDependency
from backend.core.constants import CURRENT_PHASE, RELEASE_CANDIDATE_VERSION

router = APIRouter()


@router.get("/health")
def health(container: ServiceContainerDependency) -> dict[str, str | bool | int]:
    settings = container.settings
    return {
        "status": "ok",
        "app": settings.app_name,
        "app_name": settings.app_name,
        "phase": CURRENT_PHASE,
        "version": RELEASE_CANDIDATE_VERSION,
        "mode": "DRY_RUN",
        "real_trading_enabled": settings.real_trading_enabled,
    }
