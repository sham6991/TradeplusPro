from pathlib import Path

from backend.modules.connection.websocket import FakeMarketTickerClient
from tests.phase3_helpers import connect_fake
from tests.phase4_helpers import phase4_services, register_future


def test_live_market_data_uses_module7_ticker_and_explicit_subscription(
    tmp_path: Path,
) -> None:
    connection, market = phase4_services(tmp_path)
    connect_fake(connection.manager)
    connection.manager.refresh_instruments()
    register_future(market)

    status = market.manager.start_live()
    ticker = connection.manager.get_ticker_client()
    assert isinstance(ticker, FakeMarketTickerClient)
    assert status.source_mode.value == "LIVE_ZERODHA"
    assert ticker.subscribed_tokens == {1001}
    assert ticker.modes[1001] == "quote"

    ticker.emit(
        [
            {
                "instrument_token": 1001,
                "last_price": 25000,
                "volume_traded": 1000,
            }
        ]
    )
    tick = market.manager.latest_ticks.get_latest_tick(1001)
    assert tick is not None
    assert tick.last_price == 25000
    assert connection.manager.get_permission_matrix().real_order_allowed is False
    market.shutdown()
