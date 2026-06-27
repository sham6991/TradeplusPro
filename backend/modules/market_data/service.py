"""Module 4 facade around the central market-data manager."""

from app.settings import Settings
from backend.contracts.common import ModuleStatusSnapshot
from backend.contracts.market_data import MarketDataStatus
from backend.core.audit import AuditService
from backend.core.enums import ModuleStatus
from backend.modules.connection.service import ConnectionService
from backend.modules.market_data.manager import MarketDataManager


class MarketDataService:
    def __init__(
        self,
        settings: Settings,
        connection_service: ConnectionService,
        audit_service: AuditService,
    ) -> None:
        self.manager = MarketDataManager(settings, connection_service, audit_service)

    def get_status(self) -> ModuleStatusSnapshot:
        status = self.manager.get_status()
        return ModuleStatusSnapshot(
            module="market_data",
            status=ModuleStatus.READY,
            message=status.message,
        )

    def get_data_quality_snapshot(self) -> MarketDataStatus:
        return self.manager.get_status()

    def shutdown(self) -> None:
        self.manager.shutdown()
