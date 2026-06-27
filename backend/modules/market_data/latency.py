"""Bounded in-memory latency metrics."""

from __future__ import annotations

from collections import defaultdict, deque

from backend.contracts.market_data import LatencySummary


class LatencyMonitor:
    def __init__(self, max_samples: int = 1000) -> None:
        self._samples: dict[str, deque[float]] = defaultdict(lambda: deque(maxlen=max_samples))

    def record(self, metric: str, milliseconds: float) -> None:
        self._samples[metric].append(max(0.0, milliseconds))

    def snapshot(self) -> LatencySummary:
        callback = self._latest("websocket_callback_processing_ms")
        all_samples = [sample for values in self._samples.values() for sample in values]
        return LatencySummary(
            websocket_callback_processing_ms=callback,
            tick_receive_latency_ms=self._latest("tick_receive_latency_ms"),
            exchange_to_local_latency_ms=self._latest("exchange_to_local_latency_ms"),
            latest_store_update_ms=self._latest("latest_store_update_ms"),
            queue_lag_ms=self._latest("queue_lag_ms"),
            candle_builder_lag_ms=self._latest("candle_builder_lag_ms"),
            log_write_delay_ms=self._latest("log_write_delay_ms"),
            p50_latency=self._percentile(all_samples, 50),
            p95_latency=self._percentile(all_samples, 95),
            p99_latency=self._percentile(all_samples, 99),
            sample_count=len(all_samples),
        )

    def _latest(self, metric: str) -> float:
        values = self._samples.get(metric)
        return values[-1] if values else 0.0

    @staticmethod
    def _percentile(values: list[float], percentile: int) -> float:
        if not values:
            return 0.0
        ordered = sorted(values)
        index = round((percentile / 100) * (len(ordered) - 1))
        return ordered[index]
