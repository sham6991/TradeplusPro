from pathlib import Path

import pytest

from backend.modules.connection.exceptions import ConnectionUnavailableError
from tests.phase3_helpers import connect_fake, fake_manager


def test_clients_unavailable_before_session_and_ready_after(tmp_path: Path) -> None:
    manager = fake_manager(tmp_path)
    with pytest.raises(ConnectionUnavailableError):
        manager.get_rest_client()
    with pytest.raises(ConnectionUnavailableError):
        manager.get_ticker_client()

    connect_fake(manager)
    assert manager.get_rest_client() is not None
    assert manager.get_ticker_client() is not None
    status = manager.clients.status(manager.machine.state)
    assert status.rest_client_available is True
    assert status.ticker_client_available is True
    assert "connection/subscriptions are separate" in status.ticker_client_reason
