from pathlib import Path

from app.settings import Settings
from backend.core.audit import AuditService
from backend.core.security import PassthroughTestProtector
from backend.modules.connection.adapters import FakeZerodhaClientAdapter
from backend.modules.connection.manager import ZerodhaConnectionManager
from backend.modules.connection.service import ConnectionService


def fake_manager(
    tmp_path: Path,
    *,
    adapter: FakeZerodhaClientAdapter | None = None,
) -> ZerodhaConnectionManager:
    return ZerodhaConnectionManager(
        Settings(),
        AuditService(),
        PassthroughTestProtector(),
        adapter=adapter or FakeZerodhaClientAdapter(),
        project_root=tmp_path,
    )


def fake_service(tmp_path: Path) -> ConnectionService:
    return ConnectionService(
        Settings(),
        AuditService(),
        adapter=FakeZerodhaClientAdapter(),
        protector=PassthroughTestProtector(),
        project_root=tmp_path,
    )


def connect_fake(manager: ZerodhaConnectionManager) -> str:
    manager.save_credentials("fake-api-key", "fake-api-secret", save_credentials=False)
    login = manager.generate_login_url()
    state = login.login_url.rsplit("state=", maxsplit=1)[1]
    result = manager.handle_callback({"request_token": "fake-request-token", "state": state})
    assert result.success is True
    return state
