"""Phase 6 backtesting facade owned by the application service container."""

from pathlib import Path

from app.settings import Settings
from backend.contracts.backtest_orders import (
    BacktestOrder,
    BacktestTrade,
    MissedTrade,
    SkippedSetup,
)
from backend.contracts.backtest_reports import (
    BacktestAssumption,
    BacktestExportResult,
    BacktestReliabilityReport,
    EquityCurvePoint,
)
from backend.contracts.backtesting import (
    AlignmentReport,
    BacktestAlignmentRequest,
    BacktestDataset,
    BacktestDatasetRegisterRequest,
    BacktestingStatus,
    BacktestRunRequest,
    StrategyAdapterType,
)
from backend.core.audit import AuditService
from backend.modules.backtesting.alignment import BacktestAlignmentEngine
from backend.modules.backtesting.dataset import BacktestDatasetManager
from backend.modules.backtesting.exporter import BacktestReportExporter
from backend.modules.backtesting.fixture_strategy import FixtureStrategyAdapter
from backend.modules.backtesting.module_adapter import Module1Module2Adapter
from backend.modules.backtesting.runner import BacktestRunner, BacktestRunRecord
from backend.modules.backtesting.strategy_adapter import (
    BacktestStrategyAdapter,
    DisabledStrategyAdapter,
)
from backend.modules.connection.service import ConnectionService
from backend.modules.market_behaviour.service import MarketBehaviourService
from backend.modules.schema.service import SchemaService
from backend.modules.trade_strategy.service import TradeStrategyService


class BacktestingService:
    def __init__(
        self,
        settings: Settings,
        schema_service: SchemaService,
        connection_service: ConnectionService,
        audit_service: AuditService,
        market_behaviour_service: MarketBehaviourService,
        trade_strategy_service: TradeStrategyService,
        *,
        project_root: Path | None = None,
    ) -> None:
        self.settings = settings
        self.schema_service = schema_service
        self.connection_service = connection_service
        self.audit = audit_service
        self.datasets = BacktestDatasetManager(settings)
        self.alignment = BacktestAlignmentEngine(settings, self.datasets)
        self.runner = BacktestRunner(settings, self.datasets, self.alignment)
        self.exporter = BacktestReportExporter(
            project_root or Path(__file__).resolve().parents[3],
            settings.backtest_results_save_folder,
        )
        self.module_adapter = Module1Module2Adapter(
            market_behaviour_service, trade_strategy_service
        )
        self.disabled_adapter = DisabledStrategyAdapter()
        self.runs: dict[str, BacktestRunRecord] = {}

    def get_status(self) -> BacktestingStatus:
        last = next(reversed(self.runs.values()), None) if self.runs else None
        return BacktestingStatus(
            dataset_count=len(self.datasets.list()),
            run_count=len(self.runs),
            last_backtest_status=last.session.status.value if last else None,
            warnings=[
                "Fixture strategy is TEST_ONLY.",
                "Module 1/2 strategy decisions are enabled but execute no orders directly.",
                "ZERODHA_HISTORICAL fetch is disabled in this release.",
            ],
        )

    def list_adapters(self) -> list[dict[str, object]]:
        return [
            {
                "name": self.module_adapter.get_adapter_name(),
                "type": self.module_adapter.get_adapter_type().value,
                "available": True,
                "warning": (
                    "Uses no-lookahead Module 1/2 decisions; execution stays "
                    "in the backtest simulator."
                ),
            },
            {
                "name": "Fixture Strategy Adapter [TEST_ONLY]",
                "type": StrategyAdapterType.FIXTURE_TEST_ONLY.value,
                "available": self.settings.environment in {"development", "test"},
                "warning": "TEST_ONLY; not a production strategy.",
            },
            {
                "name": self.disabled_adapter.get_adapter_name(),
                "type": self.disabled_adapter.get_adapter_type().value,
                "available": True,
            },
        ]

    def register_dataset(self, request: BacktestDatasetRegisterRequest) -> BacktestDataset:
        return self.datasets.register(request)

    def list_datasets(self) -> list[BacktestDataset]:
        return self.datasets.list()

    def preview_alignment(self, request: BacktestAlignmentRequest) -> AlignmentReport:
        return self.alignment.preview(request.dataset_ids)

    def run_backtest(self, request: BacktestRunRequest) -> BacktestRunRecord:
        adapter: BacktestStrategyAdapter
        if request.strategy_adapter is StrategyAdapterType.FIXTURE_TEST_ONLY:
            if self.settings.environment not in {"development", "test"}:
                raise ValueError("Fixture strategy is available only in development/tests.")
            if not request.fixture_signals:
                raise ValueError("Fixture backtest requires explicit fixture_signals.")
            adapter = FixtureStrategyAdapter(request.fixture_signals)
        elif request.strategy_adapter is StrategyAdapterType.MODULE_1_2_REAL:
            adapter = self.module_adapter
        elif request.strategy_adapter is StrategyAdapterType.DISABLED:
            adapter = self.disabled_adapter
        else:
            raise ValueError("Manual signal adapter is not implemented in Phase 6.")
        paper_state_before = None
        result = self.runner.run(request, adapter)
        self.runs[result.session.backtest_id] = result
        self.audit.record_event(
            module="backtesting",
            event_type="BACKTEST_COMPLETED",
            message="Historical backtest completed without broker or paper mutation.",
            details={
                "backtest_id": result.session.backtest_id,
                "strategy_adapter_type": result.session.strategy_adapter_type.value,
                "paper_state_before": paper_state_before,
            },
        )
        return result

    def list_runs(self) -> list[dict[str, object]]:
        return [record.session.model_dump(mode="json") for record in self.runs.values()]

    def get_run(self, backtest_id: str) -> BacktestRunRecord:
        try:
            return self.runs[backtest_id]
        except KeyError as error:
            raise ValueError(f"Unknown backtest run: {backtest_id}") from error

    def get_run_summary(self, backtest_id: str) -> dict[str, object]:
        record = self.get_run(backtest_id)
        return {
            "session": record.session.model_dump(mode="json"),
            "metrics": record.metrics.model_dump(mode="json"),
            "reliability": record.reliability.model_dump(mode="json"),
            "alignment": record.alignment.model_dump(mode="json"),
        }

    def get_trades(self, backtest_id: str) -> list[BacktestTrade]:
        return list(self.get_run(backtest_id).trades)

    def get_orders(self, backtest_id: str) -> list[BacktestOrder]:
        return list(self.get_run(backtest_id).orders)

    def get_equity_curve(self, backtest_id: str) -> list[EquityCurvePoint]:
        return list(self.get_run(backtest_id).equity_curve)

    def get_skipped_setups(self, backtest_id: str) -> list[SkippedSetup]:
        return list(self.get_run(backtest_id).skipped_setups)

    def get_missed_trades(self, backtest_id: str) -> list[MissedTrade]:
        return list(self.get_run(backtest_id).missed_trades)

    def get_assumptions(self, backtest_id: str) -> list[BacktestAssumption]:
        return list(self.get_run(backtest_id).assumptions)

    def get_reliability_report(self, backtest_id: str) -> BacktestReliabilityReport:
        return self.get_run(backtest_id).reliability

    def export_run(self, backtest_id: str) -> BacktestExportResult:
        record = self.get_run(backtest_id)
        payload = record.payload()
        payload["audit"] = [
            event.model_dump(mode="json") for event in self.audit.list_recent_events(100)
        ]
        result = self.exporter.export(backtest_id, payload)
        updated = record.session.model_copy(update={"report_folder": result.folder})
        record.session = updated
        return result
