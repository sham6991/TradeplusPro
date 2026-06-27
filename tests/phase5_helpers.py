from datetime import UTC, datetime
from pathlib import Path

from app.settings import Settings
from backend.contracts.market_data import (
    CanonicalTick,
    DepthLevel,
    FreshnessStatus,
    MarketDataSourceMode,
)
from backend.contracts.paper_orders import (
    PaperOrderRequest,
    PaperOrderRole,
    PaperOrderType,
    TransactionType,
)
from backend.core.audit import AuditService
from backend.core.security import PassthroughTestProtector
from backend.modules.connection.adapters import FakeZerodhaClientAdapter
from backend.modules.connection.service import ConnectionService
from backend.modules.market_data.service import MarketDataService
from backend.modules.paper_broker.service import PaperBrokerService


def phase5_services(
    tmp_path: Path,
    *,
    settings: Settings | None = None,
) -> tuple[ConnectionService, MarketDataService, PaperBrokerService]:
    configured = settings or Settings(environment="test")
    audit = AuditService(max_events=500)
    connection = ConnectionService(
        configured,
        audit,
        adapter=FakeZerodhaClientAdapter(),
        protector=PassthroughTestProtector(),
        project_root=tmp_path,
    )
    connection.manager.instruments.replace(
        [
            {
                "instrument_token": 1002,
                "exchange_token": 22,
                "tradingsymbol": "NIFTY26JUN25000CE",
                "name": "NIFTY",
                "last_price": 100,
                "expiry": "2026-12-31",
                "strike": 25000,
                "tick_size": 0.05,
                "lot_size": 75,
                "instrument_type": "CE",
                "segment": "NFO-OPT",
                "exchange": "NFO",
            },
            {
                "instrument_token": 1003,
                "exchange_token": 23,
                "tradingsymbol": "NIFTY26JUN25000PE",
                "name": "NIFTY",
                "last_price": 100,
                "expiry": "2026-12-31",
                "strike": 25000,
                "tick_size": 0.05,
                "lot_size": 75,
                "instrument_type": "PE",
                "segment": "NFO-OPT",
                "exchange": "NFO",
            },
            {
                "instrument_token": 9999,
                "exchange_token": 99,
                "tradingsymbol": "NIFTY25JUN25000CE",
                "name": "NIFTY",
                "last_price": 100,
                "expiry": "2025-06-25",
                "strike": 25000,
                "tick_size": 0.05,
                "lot_size": 75,
                "instrument_type": "CE",
                "segment": "NFO-OPT",
                "exchange": "NFO",
            },
        ]
    )
    market = MarketDataService(configured, connection, audit)
    paper = PaperBrokerService(
        configured,
        market,
        connection,
        audit,
        project_root=tmp_path,
    )
    return connection, market, paper


def set_tick(
    market: MarketDataService,
    *,
    token: int = 1002,
    symbol: str = "NIFTY26JUN25000CE",
    last_price: float = 100,
    bids: tuple[tuple[float, int], ...] = ((99.95, 75),),
    asks: tuple[tuple[float, int], ...] = ((100.0, 75),),
    quality: float = 95,
    freshness: FreshnessStatus = FreshnessStatus.LIVE_FRESH,
) -> CanonicalTick:
    tick = CanonicalTick(
        instrument_token=token,
        tradingsymbol=symbol,
        exchange="NFO",
        segment="NFO-OPT",
        instrument_type="CE" if symbol.endswith("CE") else "PE",
        last_price=last_price,
        best_bid=bids[0][0] if bids else None,
        best_ask=asks[0][0] if asks else None,
        depth={
            "buy": tuple(
                DepthLevel(price=price, quantity=quantity, orders=1) for price, quantity in bids
            ),
            "sell": tuple(
                DepthLevel(price=price, quantity=quantity, orders=1) for price, quantity in asks
            ),
        }
        if bids or asks
        else None,
        exchange_timestamp=datetime.now(UTC),
        local_received_timestamp=datetime.now(UTC),
        source="MANUAL_TEST",
        source_mode=MarketDataSourceMode.MANUAL_TEST,
        freshness_status=freshness,
        quality_score=quality,
    )
    assert market.manager.latest_ticks.update_tick(tick)
    return tick


def entry_request(
    *,
    quantity: int = 75,
    price: float = 100,
    token: int = 1002,
    symbol: str = "NIFTY26JUN25000CE",
    side: str = "CE",
) -> PaperOrderRequest:
    return PaperOrderRequest(
        order_role=PaperOrderRole.ENTRY,
        tradingsymbol=symbol,
        instrument_token=token,
        instrument_type=side,
        side=side,
        transaction_type=TransactionType.BUY,
        order_type=PaperOrderType.LIMIT,
        quantity=quantity,
        price=price,
        protective_sl_trigger_price=84,
        protective_sl_limit_price=83.5,
    )


def exit_request(*, quantity: int = 75, price: float = 105) -> PaperOrderRequest:
    return PaperOrderRequest(
        order_role=PaperOrderRole.TARGET_EXIT,
        tradingsymbol="NIFTY26JUN25000CE",
        instrument_token=1002,
        instrument_type="CE",
        side="CE",
        transaction_type=TransactionType.SELL,
        order_type=PaperOrderType.LIMIT,
        quantity=quantity,
        price=price,
    )
