"""Reconnect state foundation; readiness requires fresh post-reconnect ticks."""

from backend.contracts.market_data import ConnectionHealthState, WebSocketStatus
from backend.modules.market_data.subscriptions import SubscriptionManager


class MarketDataReconnectManager:
    def __init__(self, subscriptions: SubscriptionManager) -> None:
        self.subscriptions = subscriptions
        self.websocket_status = WebSocketStatus.DISCONNECTED
        self.connection_state = ConnectionHealthState.DISCONNECTED
        self.reconnect_attempts = 0
        self.awaiting_fresh_ticks = False

    def mark_connecting(self) -> None:
        self.websocket_status = WebSocketStatus.CONNECTING

    def mark_connected(self) -> None:
        self.websocket_status = WebSocketStatus.CONNECTED
        self.connection_state = ConnectionHealthState.CONNECTED_HEALTHY

    def mark_reconnecting(self) -> None:
        self.reconnect_attempts += 1
        self.websocket_status = WebSocketStatus.RECONNECTING
        self.connection_state = ConnectionHealthState.RECONNECTING
        self.awaiting_fresh_ticks = True
        self.subscriptions.mark_reconnect_pending()

    def mark_disconnected(self) -> None:
        self.websocket_status = WebSocketStatus.DISCONNECTED
        self.connection_state = ConnectionHealthState.DISCONNECTED

    def mark_fresh_tick(self) -> None:
        if self.awaiting_fresh_ticks:
            self.awaiting_fresh_ticks = False
            self.mark_connected()
