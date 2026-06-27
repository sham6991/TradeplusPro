from datetime import UTC, datetime, timedelta
from pathlib import Path

from app.settings import Settings
from backend.contracts.backtesting import (
    BacktestDatasetRegisterRequest,
    BacktestInstrumentRole,
    BacktestRunRequest,
    CanonicalCandle,
    FixtureSignal,
    StrategyAdapterType,
)
from backend.core.audit import AuditService
from backend.core.enums import DataQualityStatus, TradeSide
from backend.core.security import PassthroughTestProtector
from backend.modules.backtesting.service import BacktestingService
from backend.modules.connection.adapters import FakeZerodhaClientAdapter
from backend.modules.connection.service import ConnectionService
from backend.modules.market_behaviour.service import MarketBehaviourService
from backend.modules.paper_broker.service import PaperBrokerService
from backend.modules.schema.service import SchemaService
from backend.modules.trade_strategy.service import TradeStrategyService
from tests.phase4_helpers import phase4_services

BASE_TIME = datetime(2026, 1, 5, 3, 45, tzinfo=UTC)


def candle(
    minute: int,
    *,
    symbol: str,
    open_price: float = 102,
    high: float = 104,
    low: float = 99,
    close: float = 101,
    depth: dict[str, object] | None = None,
) -> CanonicalCandle:
    return CanonicalCandle(
        timestamp=BASE_TIME + timedelta(minutes=minute),
        open=open_price,
        high=high,
        low=low,
        close=close,
        volume=1000,
        oi=500,
        instrument_token=2002 if symbol.endswith("CE") else 2003,
        tradingsymbol=symbol,
        exchange="NFO",
        segment="NFO-OPT",
        instrument_type="CE" if symbol.endswith("CE") else "PE",
        timeframe="1m",
        source="TEST_CANONICAL",
        data_quality=DataQualityStatus.GOOD,
        candle_quality="VALID",
        mapping_confidence=100,
        depth=depth,
    )


def phase6_services(
    tmp_path: Path,
) -> tuple[BacktestingService, PaperBrokerService]:
    settings = Settings(environment="test")
    audit = AuditService(max_events=500)
    connection = ConnectionService(
        settings,
        audit,
        adapter=FakeZerodhaClientAdapter(),
        protector=PassthroughTestProtector(),
        project_root=tmp_path,
    )
    _, market = phase4_services(tmp_path)
    schema = SchemaService(settings)
    paper = PaperBrokerService(settings, market, connection, audit, project_root=tmp_path)
    market_behaviour = MarketBehaviourService(settings, market, schema, connection, audit)
    trade_strategy = TradeStrategyService(
        settings,
        market_behaviour,
        market,
        connection,
        schema,
        audit,
    )
    backtest = BacktestingService(
        settings,
        schema,
        connection,
        audit,
        market_behaviour,
        trade_strategy,
        project_root=tmp_path,
    )
    return backtest, paper


def register_execution(
    service: BacktestingService,
    *,
    dataset_id: str = "ce-data",
    records: list[CanonicalCandle] | None = None,
    lot_size: int | None = 75,
    tick_size: float | None = 0.05,
) -> str:
    result = service.register_dataset(
        BacktestDatasetRegisterRequest(
            dataset_id=dataset_id,
            file_name="ce.csv",
            instrument_role=BacktestInstrumentRole.SELECTED_CE_EXECUTION,
            tradingsymbol="NIFTY26JAN25000CE",
            exchange="NFO",
            segment="NFO-OPT",
            instrument_type="CE",
            instrument_token=2002,
            records=records
            or [
                candle(0, symbol="NIFTY26JAN25000CE"),
                candle(1, symbol="NIFTY26JAN25000CE"),
                candle(
                    2,
                    symbol="NIFTY26JAN25000CE",
                    open_price=105,
                    high=112,
                    low=104,
                    close=110,
                ),
            ],
            lot_size=lot_size,
            tick_size=tick_size,
        )
    )
    return result.dataset_id


def register_futures(service: BacktestingService) -> str:
    records = [
        CanonicalCandle(
            timestamp=BASE_TIME + timedelta(minutes=minute),
            open=25000,
            high=25020,
            low=24980,
            close=25010,
            volume=10000,
            oi=20000,
            instrument_token=1001,
            tradingsymbol="NIFTY26JANFUT",
            exchange="NFO",
            segment="NFO-FUT",
            instrument_type="FUT",
            timeframe="1m",
            source="TEST_CANONICAL",
            data_quality=DataQualityStatus.GOOD,
            candle_quality="VALID",
            mapping_confidence=100,
        )
        for minute in range(3)
    ]
    return service.register_dataset(
        BacktestDatasetRegisterRequest(
            dataset_id="futures-data",
            file_name="futures.csv",
            instrument_role=BacktestInstrumentRole.NIFTY_FUTURES_PRIMARY,
            tradingsymbol="NIFTY26JANFUT",
            exchange="NFO",
            segment="NFO-FUT",
            instrument_type="FUT",
            instrument_token=1001,
            records=records,
            lot_size=75,
            tick_size=0.05,
        )
    ).dataset_id


def fixture_run_request(
    dataset_ids: list[str],
    *,
    entry: float = 100,
    target: float = 110,
    sl_trigger: float = 84,
    sl_limit: float = 83.5,
) -> BacktestRunRequest:
    return BacktestRunRequest(
        dataset_ids=dataset_ids,
        strategy_adapter=StrategyAdapterType.FIXTURE_TEST_ONLY,
        selected_ce_contract="NIFTY26JAN25000CE",
        fixture_signals=[
            FixtureSignal(
                timestamp=BASE_TIME,
                side=TradeSide.CE,
                entry_limit_price=entry,
                sl_trigger_price=sl_trigger,
                sl_limit_price=sl_limit,
                target_limit_price=target,
            )
        ],
    )
