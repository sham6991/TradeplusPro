"""Application route exports."""

from backend.api.routes.backtesting import router as backtesting_router
from backend.api.routes.broker_execution import router as broker_execution_router
from backend.api.routes.connection import router as connection_router
from backend.api.routes.data_health import router as data_health_router
from backend.api.routes.health import router as health_router
from backend.api.routes.kite import router as kite_router
from backend.api.routes.live_ops import router as live_ops_router
from backend.api.routes.market_behaviour import router as market_behaviour_router
from backend.api.routes.market_data import router as market_data_router
from backend.api.routes.modules import router as modules_router
from backend.api.routes.paper import router as paper_router
from backend.api.routes.real_mode import router as real_mode_router
from backend.api.routes.safety import router as safety_router
from backend.api.routes.schema import router as schema_router
from backend.api.routes.settings import router as settings_router
from backend.api.routes.status import router as status_router
from backend.api.routes.trade_strategy import router as trade_strategy_router
from backend.api.routes.ui_state import router as ui_state_router

__all__ = [
    "health_router",
    "backtesting_router",
    "broker_execution_router",
    "connection_router",
    "data_health_router",
    "kite_router",
    "live_ops_router",
    "market_data_router",
    "market_behaviour_router",
    "modules_router",
    "paper_router",
    "real_mode_router",
    "safety_router",
    "schema_router",
    "settings_router",
    "status_router",
    "trade_strategy_router",
    "ui_state_router",
]
