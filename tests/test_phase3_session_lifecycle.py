from pathlib import Path

import pytest

from backend.contracts.connection import ConnectionSessionState
from backend.modules.connection.adapters import FakeZerodhaClientAdapter
from backend.modules.connection.exceptions import ConnectionUnavailableError
from tests.phase3_helpers import connect_fake, fake_manager


def test_default_status_and_login_requires_credentials(tmp_path: Path) -> None:
    manager = fake_manager(tmp_path)
    status = manager.get_connection_status()
    assert status.connection_state is ConnectionSessionState.NOT_CONFIGURED
    assert status.session_valid is False
    assert status.permission_matrix.real_order_allowed is False
    with pytest.raises(ConnectionUnavailableError):
        manager.generate_login_url()


def test_login_url_and_callback_success(tmp_path: Path) -> None:
    manager = fake_manager(tmp_path)
    manager.save_credentials("fake-api-key", "super-secret", save_credentials=False)
    login = manager.generate_login_url()
    assert "super-secret" not in login.login_url
    assert "state=" in login.login_url
    state = login.login_url.rsplit("state=", maxsplit=1)[1]
    result = manager.handle_callback({"request_token": "single-use-token", "state": state})
    assert result.success is True
    assert manager.session_valid is True
    assert manager.machine.state is ConnectionSessionState.SESSION_VALID
    assert "fake-access-token" not in result.model_dump_json()


def test_callback_failures_are_safe(tmp_path: Path) -> None:
    manager = fake_manager(tmp_path)
    manager.save_credentials("fake-api-key", "super-secret", save_credentials=False)
    manager.generate_login_url()
    missing = manager.handle_callback({})
    assert missing.success is False
    assert "request token" in missing.message

    manager = fake_manager(tmp_path / "second")
    manager.save_credentials("fake-api-key", "super-secret", save_credentials=False)
    manager.generate_login_url()
    invalid_state = manager.handle_callback({"request_token": "token", "state": "wrong"})
    assert invalid_state.success is False
    assert "state" in invalid_state.message


def test_session_validation_failure_revokes_clients(tmp_path: Path) -> None:
    adapter = FakeZerodhaClientAdapter(validation_succeeds=False)
    manager = fake_manager(tmp_path, adapter=adapter)
    manager.save_credentials("fake-api-key", "super-secret", save_credentials=False)
    login = manager.generate_login_url()
    state = login.login_url.rsplit("state=", maxsplit=1)[1]
    result = manager.handle_callback({"request_token": "token", "state": state})
    assert result.success is False
    assert manager.session_valid is False
    assert manager.get_permission_matrix().real_order_allowed is False


def test_token_exchange_failure_clears_session(tmp_path: Path) -> None:
    adapter = FakeZerodhaClientAdapter(exchange_succeeds=False)
    manager = fake_manager(tmp_path, adapter=adapter)
    manager.save_credentials("fake-api-key", "super-secret", save_credentials=False)
    login = manager.generate_login_url()
    state = login.login_url.rsplit("state=", maxsplit=1)[1]
    result = manager.handle_callback({"request_token": "token", "state": state})
    assert result.success is False
    assert manager.machine.state is ConnectionSessionState.ERROR
    assert manager.session_valid is False
    assert manager.get_permission_matrix().rest_client_available is False


def test_logout_clears_session_but_preserves_memory_credentials(tmp_path: Path) -> None:
    manager = fake_manager(tmp_path)
    connect_fake(manager)
    status = manager.logout()
    assert status.session_valid is False
    assert status.credentials.configured is True
    assert status.permission_matrix.real_order_allowed is False
