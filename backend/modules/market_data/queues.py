"""Bounded non-critical queues that never block the latest-tick fast path."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from queue import Empty, Full, Queue
from typing import Generic, TypeVar

from backend.contracts.market_data import CanonicalTick

T = TypeVar("T")


@dataclass(frozen=True)
class QueuedTick:
    tick: CanonicalTick
    enqueued_at: datetime


class BoundedDropOldestQueue(Generic[T]):
    def __init__(self, max_size: int) -> None:
        self.queue: Queue[T] = Queue(maxsize=max_size)
        self.dropped = 0

    @property
    def max_size(self) -> int:
        return self.queue.maxsize

    def offer(self, item: T) -> bool:
        try:
            self.queue.put_nowait(item)
            return True
        except Full:
            try:
                self.queue.get_nowait()
                self.queue.task_done()
            except Empty:
                pass
            self.dropped += 1
            try:
                self.queue.put_nowait(item)
            except Full:
                return False
            return False

    def poll(self) -> T | None:
        try:
            item = self.queue.get_nowait()
        except Empty:
            return None
        self.queue.task_done()
        return item

    def size(self) -> int:
        return self.queue.qsize()


class MarketDataQueues:
    def __init__(
        self,
        *,
        critical_size: int,
        candle_size: int,
        ui_size: int,
        audit_size: int,
    ) -> None:
        self.critical_event_queue = BoundedDropOldestQueue[object](critical_size)
        self.candle_tick_queue = BoundedDropOldestQueue[QueuedTick](candle_size)
        self.ui_update_queue = BoundedDropOldestQueue[object](ui_size)
        self.audit_log_queue = BoundedDropOldestQueue[object](audit_size)
        self.order_update_queue = BoundedDropOldestQueue[object](critical_size)

    def sizes(self) -> dict[str, int]:
        return {
            "critical": self.critical_event_queue.size(),
            "candle": self.candle_tick_queue.size(),
            "ui": self.ui_update_queue.size(),
            "audit": self.audit_log_queue.size(),
            "order_update": self.order_update_queue.size(),
        }

    def max_sizes(self) -> dict[str, int]:
        return {
            "critical": self.critical_event_queue.max_size,
            "candle": self.candle_tick_queue.max_size,
            "ui": self.ui_update_queue.max_size,
            "audit": self.audit_log_queue.max_size,
            "order_update": self.order_update_queue.max_size,
        }

    def dropped(self) -> int:
        return sum(
            queue.dropped
            for queue in (
                self.critical_event_queue,
                self.candle_tick_queue,
                self.ui_update_queue,
                self.audit_log_queue,
                self.order_update_queue,
            )
        )
