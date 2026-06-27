"""Phase 5 paper-broker facade."""

from pathlib import Path

from app.settings import Settings
from backend.contracts.common import ModuleStatusSnapshot
from backend.contracts.paper_account import PaperAccount, PaperLedgerEntry, PaperSession
from backend.contracts.paper_broker import PaperBrokerStatus
from backend.contracts.paper_orders import (
    PaperFillCheckRequest,
    PaperFillResult,
    PaperOrder,
    PaperOrderCancelRequest,
    PaperOrderModifyRequest,
    PaperOrderRequest,
    PaperTrade,
)
from backend.contracts.paper_reports import (
    PaperExportRequest,
    PaperExportResult,
    PaperRealReadiness,
    PaperSessionSummary,
    PaperStressTestRequest,
    PaperStressTestResult,
)
from backend.core.audit import AuditService
from backend.core.enums import ModuleStatus
from backend.modules.connection.service import ConnectionService
from backend.modules.market_data.service import MarketDataService
from backend.modules.paper_broker.manager import PaperBrokerManager


class PaperBrokerService:
    def __init__(
        self,
        settings: Settings,
        market_data_service: MarketDataService,
        connection_service: ConnectionService,
        audit_service: AuditService,
        *,
        project_root: Path | None = None,
    ) -> None:
        self.manager = PaperBrokerManager(
            settings,
            market_data_service,
            connection_service,
            audit_service,
            project_root=project_root,
        )

    def get_status(self) -> PaperBrokerStatus:
        return self.manager.get_status()

    def get_module_status(self) -> ModuleStatusSnapshot:
        return ModuleStatusSnapshot(
            module="paper_broker",
            status=ModuleStatus.READY,
            message=self.manager.get_status().message,
        )

    def get_account(self) -> PaperAccount:
        return self.manager.account

    def reset_account(
        self, initial_balance: float, reason: str, confirmation: bool
    ) -> PaperAccount:
        return self.manager.reset_account(initial_balance, reason, confirmation)

    def get_session(self) -> PaperSession | None:
        return self.manager.session

    def close_session(self, confirmation: bool) -> PaperSession:
        return self.manager.close_session(confirmation)

    def submit_paper_order(self, request: PaperOrderRequest) -> PaperOrder:
        return self.manager.submit(request)

    def cancel_paper_order(self, request: PaperOrderCancelRequest) -> PaperOrder:
        return self.manager.cancel(request)

    def modify_paper_order(self, request: PaperOrderModifyRequest) -> PaperOrder:
        return self.manager.modify(request)

    def get_orders(self) -> list[PaperOrder]:
        return list(self.manager.orders)

    def get_trades(self) -> list[PaperTrade]:
        return list(self.manager.trades)

    def get_ledger(self) -> list[PaperLedgerEntry]:
        return list(self.manager.ledger)

    def get_real_readiness(self) -> PaperRealReadiness:
        return self.manager.readiness()

    def get_summary(self) -> PaperSessionSummary:
        return self.manager.summary()

    def export_reports(self, request: PaperExportRequest) -> PaperExportResult:
        return self.manager.export(request)

    def run_replay(self) -> dict[str, object]:
        return self.manager.start_replay()

    def stop_replay(self) -> dict[str, object]:
        return self.manager.stop_replay()

    def run_stress_test(self, request: PaperStressTestRequest) -> PaperStressTestResult:
        return self.manager.run_stress_test(request)

    def simulate_fill_check(self, request: PaperFillCheckRequest) -> PaperFillResult:
        return self.manager.simulate_fill_check(request)
