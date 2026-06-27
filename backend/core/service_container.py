"""Single dependency registry for all application services."""

from typing import Any

from app.settings import Settings
from backend.contracts.ui import AppStateSnapshot
from backend.core.app_state import build_app_snapshot
from backend.core.audit import AuditService
from backend.modules.backtesting import BacktestingService
from backend.modules.broker_execution import BrokerExecutionService
from backend.modules.connection import ConnectionService
from backend.modules.live_ops import LiveOpsService
from backend.modules.market_behaviour import MarketBehaviourService
from backend.modules.market_data import MarketDataService
from backend.modules.paper_broker import PaperBrokerService
from backend.modules.real_mode import RealModeService
from backend.modules.schema import SchemaService
from backend.modules.settings import SettingsService
from backend.modules.trade_strategy import TradeStrategyService


class ServiceContainer:
    """Own each service exactly once for the lifetime of one FastAPI app."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.audit_service = AuditService()
        self.settings_service = SettingsService(settings)
        self.connection_service = ConnectionService(settings, self.audit_service)
        self.market_data_service = MarketDataService(
            settings, self.connection_service, self.audit_service
        )
        self.schema_service = SchemaService(settings)
        self.market_behaviour_service = MarketBehaviourService(
            settings,
            self.market_data_service,
            self.schema_service,
            self.connection_service,
            self.audit_service,
        )
        self.trade_strategy_service = TradeStrategyService(
            settings,
            self.market_behaviour_service,
            self.market_data_service,
            self.connection_service,
            self.schema_service,
            self.audit_service,
        )
        self.broker_execution_service = BrokerExecutionService(
            settings,
            self.trade_strategy_service,
            self.market_data_service,
            self.connection_service,
            self.audit_service,
        )
        self.paper_broker_service = PaperBrokerService(
            settings,
            self.market_data_service,
            self.connection_service,
            self.audit_service,
        )
        self.backtesting_service = BacktestingService(
            settings,
            self.schema_service,
            self.connection_service,
            self.audit_service,
            self.market_behaviour_service,
            self.trade_strategy_service,
        )
        self.real_mode_service = RealModeService(settings, self)
        self.live_ops_service = LiveOpsService(settings, self)

        from backend.modules.ui_state import UiStateService

        self.ui_state_service = UiStateService(self)

    def get_app_snapshot(self) -> AppStateSnapshot:
        return build_app_snapshot(self, self.settings)

    def get_module_statuses(self) -> dict[str, Any]:
        return {
            "settings": self.settings_service.get_status(),
            "connection": self.connection_service.get_status(),
            "market_data": self.market_data_service.get_status(),
            "market_behaviour": self.market_behaviour_service.get_status(),
            "trade_strategy": self.trade_strategy_service.get_status(),
            "broker_execution": self.broker_execution_service.get_status(),
            "paper_broker": self.paper_broker_service.get_status(),
            "backtesting": self.backtesting_service.get_status(),
            "real_mode": self.real_mode_service.get_status_snapshot(),
            "live_ops": self.live_ops_service.get_status(),
            "schema": self.schema_service.get_status(),
            "ui_state": self.ui_state_service.get_status(),
            "audit": self.audit_service.get_status(),
        }
