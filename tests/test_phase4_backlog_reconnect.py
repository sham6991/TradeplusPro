from backend.contracts.market_data import BacklogState
from backend.contracts.subscriptions import (
    SubscriptionMode,
    SubscriptionRecord,
    SubscriptionRole,
    SubscriptionStatus,
)
from backend.modules.market_data.backlog import BacklogMonitor
from backend.modules.market_data.queues import MarketDataQueues
from backend.modules.market_data.reconnect import MarketDataReconnectManager
from backend.modules.market_data.subscriptions import SubscriptionManager


def test_bounded_queue_backlog_and_drop() -> None:
    queues = MarketDataQueues(critical_size=10, candle_size=10, ui_size=10, audit_size=10)
    monitor = BacklogMonitor(queues)
    assert monitor.state() is BacklogState.NORMAL
    for value in range(10):
        queues.ui_update_queue.offer(value)
    assert monitor.state() is BacklogState.CRITICAL_BACKLOG
    queues.ui_update_queue.offer(11)
    assert queues.ui_update_queue.dropped == 1


def test_reconnect_marks_subscriptions_pending() -> None:
    subscriptions = SubscriptionManager()
    subscriptions.register_subscription(
        SubscriptionRecord(
            instrument_token=1,
            tradingsymbol="NIFTYFUT",
            exchange="NFO",
            role=SubscriptionRole.NIFTY_FUTURES_PRIMARY,
            mode=SubscriptionMode.QUOTE,
            subscribed=True,
            subscription_status=SubscriptionStatus.ACTIVE,
        )
    )
    reconnect = MarketDataReconnectManager(subscriptions)
    reconnect.mark_reconnecting()
    assert reconnect.awaiting_fresh_ticks is True
    assert (
        subscriptions.get_subscription(1).subscription_status  # type: ignore[union-attr]
        is SubscriptionStatus.PENDING
    )
