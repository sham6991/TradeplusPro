from pathlib import Path

from backend.contracts.connection import StaticIpStatus
from tests.phase3_helpers import connect_fake, fake_manager


def test_permissions_default_and_after_session_still_block_real_paper(tmp_path: Path) -> None:
    manager = fake_manager(tmp_path)
    default = manager.get_permission_matrix()
    assert default.backtest_csv_allowed is True
    assert default.historical_fetch_allowed is False
    assert default.paper_live_allowed is False
    assert default.real_order_allowed is False
    assert default.real_order_block_reason

    connect_fake(manager)
    connected = manager.get_permission_matrix()
    assert connected.session_valid is True
    assert connected.historical_fetch_allowed is True
    assert connected.websocket_available is True
    assert connected.paper_live_allowed is False
    assert connected.real_order_allowed is False
    assert connected.capability_flags.can_place_orders is False


def test_static_ip_default_does_not_unlock_real(tmp_path: Path) -> None:
    manager = fake_manager(tmp_path)
    matrix = manager.get_permission_matrix()
    assert matrix.static_ip_status in {
        StaticIpStatus.STATIC_IP_UNKNOWN,
        StaticIpStatus.STATIC_IP_REQUIRED_FOR_REAL_ORDERS,
    }
    assert matrix.real_order_allowed is False
