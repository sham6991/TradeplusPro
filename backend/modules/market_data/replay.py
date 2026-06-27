"""Deterministic fake tick source for development and tests."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any, Protocol

from backend.contracts.market_data import ReplayTickRequest
from backend.core.time_utils import utc_now


class TickSink(Protocol):
    def ingest_replay_packets(self, packets: list[dict[str, Any]]) -> int: ...


class ReplayTickEngine:
    def __init__(self, sink: TickSink) -> None:
        self.sink = sink
        self.running = False

    def start(self) -> None:
        self.running = True

    def stop(self) -> None:
        self.running = False

    def inject(self, request: ReplayTickRequest) -> int:
        if not self.running:
            raise RuntimeError("Replay source is not running")
        depth = None
        if request.best_bid is not None or request.best_ask is not None:
            depth = {
                "buy": (
                    [{"price": request.best_bid, "quantity": 10, "orders": 1}]
                    if request.best_bid is not None
                    else []
                ),
                "sell": (
                    [{"price": request.best_ask, "quantity": 10, "orders": 1}]
                    if request.best_ask is not None
                    else []
                ),
            }
        return self.sink.ingest_replay_packets(
            [
                {
                    "instrument_token": request.instrument_token,
                    "last_price": request.last_price,
                    "volume_traded": request.volume_traded,
                    "oi": request.oi,
                    "depth": depth,
                    "exchange_timestamp": request.exchange_timestamp or utc_now(),
                    "last_trade_time": request.last_trade_time or utc_now(),
                }
            ]
        )

    def deterministic_ticks(
        self,
        token: int,
        *,
        start_price: float,
        count: int = 5,
        start_time: datetime | None = None,
    ) -> list[dict[str, Any]]:
        start = start_time or utc_now()
        return [
            {
                "instrument_token": token,
                "last_price": start_price + index,
                "volume_traded": 1000 + index * 10,
                "oi": 5000 + index,
                "exchange_timestamp": start + timedelta(seconds=index * 15),
                "last_trade_time": start + timedelta(seconds=index * 15),
            }
            for index in range(count)
        ]
