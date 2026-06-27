"""Backend-owned UI and application state snapshots."""

from datetime import datetime
from typing import Any

from pydantic import Field

from backend.contracts.backtesting import BacktestingStatus
from backend.contracts.broker_execution import BrokerExecutionState
from backend.contracts.common import ContractModel
from backend.contracts.connection import ConnectionPermissionMatrix
from backend.contracts.market_behaviour import MarketBehaviourDecision
from backend.contracts.market_data import MarketDataStatus
from backend.contracts.paper_broker import PaperBrokerStatus
from backend.contracts.trade_strategy import TradeStrategyDecision
from backend.core.enums import AppMode
from backend.core.time_utils import utc_now


class AppStateSnapshot(ContractModel):
    app_name: str
    phase: int = 14
    release_candidate_version: str = "0.14.0-rc1"
    real_mode_limitation: str = "CONTROLLED_1_LOT_ONLY"
    max_real_lots: int = 1
    real_expansion_allowed: bool = False
    environment: str
    current_mode: AppMode = AppMode.DRY_RUN
    server_status: str
    real_trading_enabled: bool = False
    paper_trading_enabled: bool = False
    backtest_enabled: bool = False
    dry_run_enabled: bool = True
    connection: ConnectionPermissionMatrix
    market_data: MarketDataStatus
    market_behaviour: MarketBehaviourDecision
    trade_strategy: TradeStrategyDecision
    broker_execution: BrokerExecutionState
    paper_broker: PaperBrokerStatus
    backtesting: BacktestingStatus
    safety_warnings: list[str] = Field(default_factory=list)
    production_readiness_score: int = 0
    active_blockers: list[str] = Field(default_factory=list)
    release_warnings: list[str] = Field(default_factory=list)
    generated_at: datetime = Field(default_factory=utc_now)


class UiStateSnapshot(ContractModel):
    app: AppStateSnapshot
    module_statuses: dict[str, Any]
    generated_at: datetime = Field(default_factory=utc_now)
