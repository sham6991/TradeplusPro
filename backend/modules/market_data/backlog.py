"""Queue pressure and non-critical drop monitoring."""

from __future__ import annotations

from backend.contracts.market_data import BacklogSnapshot, BacklogState
from backend.modules.market_data.queues import MarketDataQueues


class BacklogMonitor:
    def __init__(self, queues: MarketDataQueues) -> None:
        self.queues = queues
        self.coalesced_ticks = 0
        self.candle_queue_lag = 0.0
        self.audit_queue_lag = 0.0
        self.ui_queue_lag = 0.0

    def state(self) -> BacklogState:
        sizes = self.queues.sizes()
        maxima = self.queues.max_sizes()
        ratio = max((sizes[name] / maxima[name] if maxima[name] else 0) for name in sizes)
        if ratio >= 0.95:
            return BacklogState.CRITICAL_BACKLOG
        if ratio >= 0.75:
            return BacklogState.SERIOUS_BACKLOG
        if ratio >= 0.5:
            return BacklogState.MILD_BACKLOG
        return BacklogState.NORMAL

    def snapshot(self) -> BacklogSnapshot:
        state = self.state()
        warning = None if state is BacklogState.NORMAL else f"Queue pressure is {state.value}."
        return BacklogSnapshot(
            queue_sizes=self.queues.sizes(),
            queue_max_sizes=self.queues.max_sizes(),
            dropped_noncritical_events=self.queues.dropped(),
            coalesced_ticks=self.coalesced_ticks,
            candle_queue_lag=self.candle_queue_lag,
            audit_queue_lag=self.audit_queue_lag,
            ui_queue_lag=self.ui_queue_lag,
            backlog_state=state,
            last_backlog_warning=warning,
        )
