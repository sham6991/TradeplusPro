"""Module 7 facade around the central ZerodhaConnectionManager."""

from pathlib import Path

from app.settings import Settings
from backend.contracts.common import ModuleStatusSnapshot
from backend.contracts.connection import ConnectionPermissionMatrix, ConnectionStatus
from backend.core.audit import AuditService
from backend.core.enums import ModuleStatus
from backend.core.security import SecretProtector, WindowsDpapiProtector
from backend.modules.connection.adapters import ZerodhaClientAdapter
from backend.modules.connection.manager import ZerodhaConnectionManager


class ConnectionService:
    def __init__(
        self,
        settings: Settings,
        audit_service: AuditService,
        *,
        adapter: ZerodhaClientAdapter | None = None,
        protector: SecretProtector | None = None,
        project_root: Path | None = None,
    ) -> None:
        self.manager = ZerodhaConnectionManager(
            settings,
            audit_service,
            protector or WindowsDpapiProtector(),
            adapter=adapter,
            project_root=project_root,
        )

    def get_status(self) -> ModuleStatusSnapshot:
        state = self.manager.machine.state
        return ModuleStatusSnapshot(
            module="connection",
            status=(ModuleStatus.READY if self.manager.session_valid else ModuleStatus.LOCKED),
            message=f"Zerodha connection state: {state.value}.",
        )

    def get_connection_status(self) -> ConnectionStatus:
        return self.manager.get_connection_status()

    def get_permission_matrix(self) -> ConnectionPermissionMatrix:
        return self.manager.get_permission_matrix()
