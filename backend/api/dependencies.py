"""FastAPI dependencies for the single app-owned service container."""

from typing import Annotated

from fastapi import Depends, Request

from backend.core.service_container import ServiceContainer


def get_service_container(request: Request) -> ServiceContainer:
    container = request.app.state.services
    if not isinstance(container, ServiceContainer):
        raise RuntimeError("Service container is not initialized")
    return container


ServiceContainerDependency = Annotated[ServiceContainer, Depends(get_service_container)]
