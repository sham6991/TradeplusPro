"""Historical cursor that exposes only data at or before simulated time."""

from __future__ import annotations

from datetime import datetime

from backend.contracts.backtesting import (
    BacktestInstrumentRole,
    CanonicalCandle,
    HistoricalDecisionContext,
)
from backend.modules.backtesting.dataset import BacktestDatasetManager


class BacktestHistoricalClock:
    def __init__(self, datasets: BacktestDatasetManager, dataset_ids: list[str]) -> None:
        self.datasets = datasets
        self.dataset_ids = dataset_ids
        self.timeline = sorted(
            {
                candle.timestamp
                for dataset_id in dataset_ids
                for candle in datasets.records(dataset_id)
            }
        )
        self.index = -1

    def current_time(self) -> datetime | None:
        return self.timeline[self.index] if 0 <= self.index < len(self.timeline) else None

    def advance(self) -> datetime | None:
        if self.index + 1 >= len(self.timeline):
            return None
        self.index += 1
        return self.timeline[self.index]

    def context_at(self, decision_time: datetime) -> HistoricalDecisionContext:
        by_role: dict[BacktestInstrumentRole, tuple[CanonicalCandle, ...]] = {}
        for dataset_id in self.dataset_ids:
            metadata = self.datasets.get(dataset_id)
            by_role[metadata.instrument_role] = tuple(
                candle
                for candle in self.datasets.records(dataset_id)
                if candle.timestamp <= decision_time
            )

        def history(role: BacktestInstrumentRole) -> tuple[CanonicalCandle, ...]:
            return by_role.get(role, ())

        futures = history(BacktestInstrumentRole.NIFTY_FUTURES_PRIMARY)
        spot = history(BacktestInstrumentRole.NIFTY_SPOT_CONTEXT)
        bank = history(BacktestInstrumentRole.BANKNIFTY_CONTEXT)
        ce = history(BacktestInstrumentRole.SELECTED_CE_EXECUTION)
        pe = history(BacktestInstrumentRole.SELECTED_PE_EXECUTION)
        exact_execution = any(
            values and values[-1].timestamp == decision_time for values in (ce, pe)
        )
        quality_values = [
            self.datasets.get(dataset_id).data_quality_score for dataset_id in self.dataset_ids
        ]
        return HistoricalDecisionContext(
            decision_time=decision_time,
            visible_futures_history=futures,
            visible_spot_history=spot,
            visible_banknifty_history=bank,
            visible_selected_ce_history=ce,
            visible_selected_pe_history=pe,
            latest_futures_candle=futures[-1] if futures else None,
            latest_spot_candle=spot[-1] if spot else None,
            latest_banknifty_candle=bank[-1] if bank else None,
            latest_selected_ce_candle=ce[-1] if ce else None,
            latest_selected_pe_candle=pe[-1] if pe else None,
            context_quality=sum(quality_values) / len(quality_values),
            execution_data_available=exact_execution,
        )

    @staticmethod
    def assert_no_future_data(data_timestamp: datetime, decision_time: datetime) -> None:
        if data_timestamp > decision_time:
            raise ValueError("No-lookahead guard blocked future candle access.")
