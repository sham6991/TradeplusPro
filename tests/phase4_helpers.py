from pathlib import Path

from app.settings import Settings
from backend.contracts.subscriptions import (
    RegisterSubscriptionRequest,
    SubscriptionRole,
)
from backend.core.audit import AuditService
from backend.core.security import PassthroughTestProtector
from backend.modules.connection.adapters import FakeZerodhaClientAdapter
from backend.modules.connection.service import ConnectionService
from backend.modules.market_data.service import MarketDataService


def phase4_services(tmp_path: Path) -> tuple[ConnectionService, MarketDataService]:
    settings = Settings(environment="test")
    audit = AuditService()
    connection = ConnectionService(
        settings,
        audit,
        adapter=FakeZerodhaClientAdapter(),
        protector=PassthroughTestProtector(),
        project_root=tmp_path,
    )
    market = MarketDataService(settings, connection, audit)
    return connection, market


def register_future(market: MarketDataService, token: int = 1001) -> None:
    market.manager.register_subscription(
        RegisterSubscriptionRequest(
            instrument_token=token,
            tradingsymbol="NIFTY26JUNFUT",
            exchange="NFO",
            segment="NFO-FUT",
            instrument_type="FUT",
            role=SubscriptionRole.NIFTY_FUTURES_PRIMARY,
        )
    )
