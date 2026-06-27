from fastapi.testclient import TestClient

from backend.core.service_container import ServiceContainer
from backend.main import app


def test_app_uses_one_service_container() -> None:
    container = app.state.services
    assert isinstance(container, ServiceContainer)
    assert app.state.app_context.services is container

    with TestClient(app) as client:
        assert client.get("/api/status").status_code == 200
        assert app.state.services is container
        assert app.state.app_context.services is container


def test_service_instances_are_initialized_once() -> None:
    container = app.state.services
    assert container.settings_service is container.settings_service
    assert container.connection_service is container.connection_service
    assert container.broker_execution_service is container.broker_execution_service
    assert container.ui_state_service is container.ui_state_service
