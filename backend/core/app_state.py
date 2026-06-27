"""App-state composition from module-owned snapshots."""

from typing import TYPE_CHECKING

from app.settings import Settings
from backend.contracts.ui import AppStateSnapshot
from backend.core.constants import CURRENT_PHASE, RELEASE_CANDIDATE_VERSION, SERVER_STATUS
from backend.core.enums import AppMode


def build_app_snapshot(container: "ServiceContainer", settings: Settings) -> AppStateSnapshot:
    live_ops = container.live_ops_service.get_live_ops_snapshot()
    return AppStateSnapshot(
        app_name=settings.app_name,
        phase=CURRENT_PHASE,
        release_candidate_version=RELEASE_CANDIDATE_VERSION,
        environment=settings.environment,
        current_mode=AppMode.DRY_RUN,
        server_status=SERVER_STATUS,
        real_trading_enabled=settings.real_trading_enabled,
        paper_trading_enabled=settings.paper_trading_enabled,
        backtest_enabled=settings.backtest_enabled,
        dry_run_enabled=settings.dry_run_enabled,
        connection=container.connection_service.get_permission_matrix(),
        market_data=container.market_data_service.get_data_quality_snapshot(),
        market_behaviour=container.market_behaviour_service.get_current_decision(),
        trade_strategy=container.trade_strategy_service.get_current_decision(),
        broker_execution=container.broker_execution_service.get_execution_state(),
        paper_broker=container.paper_broker_service.get_status(),
        backtesting=container.backtesting_service.get_status(),
        safety_warnings=[
            "Real trading is locked.",
            "Paper mode is virtual and cannot call Zerodha order APIs.",
            "Market data is observational and cannot authorize orders.",
            "Trade Strategy produces unexecuted Module 3 instructions only.",
            "Phase 9 validates dry-run/fake execution; general real broker writes remain locked.",
            "Phase 12 RealModeService computes any controlled real permission at runtime.",
            "Phase 14 UI reads backend snapshots only and contains no trading decision logic.",
        ],
        production_readiness_score=live_ops.production_readiness_score,
        active_blockers=live_ops.active_blockers,
        release_warnings=live_ops.active_warnings,
    )


if TYPE_CHECKING:
    from backend.core.service_container import ServiceContainer
