"""Connection-health snapshot helper for Phase 4."""

from datetime import datetime

from backend.contracts.market_data import (
    ConnectionHealthState,
    MarketDataConnectionHealth,
)


class MarketDataConnectionHealthEngine:
    def snapshot(
        self,
        *,
        state: ConnectionHealthState,
        websocket_connected: bool,
        rest_reachable: bool,
        last_tick_time: datetime | None,
        reconnect_attempts: int,
        queue_lag: float,
        processing_lag: float,
    ) -> MarketDataConnectionHealth:
        return MarketDataConnectionHealth(
            state=state,
            zerodha_websocket_connected=websocket_connected,
            zerodha_rest_reachable=rest_reachable,
            last_tick_time=last_tick_time,
            reconnect_attempts=reconnect_attempts,
            queue_lag=queue_lag,
            processing_lag=processing_lag,
        )
