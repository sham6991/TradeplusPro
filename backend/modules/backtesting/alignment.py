"""Exact execution and previous-only context timestamp alignment."""

from __future__ import annotations

from bisect import bisect_right
from datetime import datetime

from app.settings import Settings
from backend.contracts.backtesting import (
    AlignmentReport,
    BacktestInstrumentRole,
    CanonicalCandle,
)
from backend.modules.backtesting.dataset import BacktestDatasetManager

_EXECUTION_ROLES = {
    BacktestInstrumentRole.SELECTED_CE_EXECUTION,
    BacktestInstrumentRole.SELECTED_PE_EXECUTION,
}


class BacktestAlignmentEngine:
    def __init__(self, settings: Settings, datasets: BacktestDatasetManager) -> None:
        self.settings = settings
        self.datasets = datasets

    def preview(self, dataset_ids: list[str]) -> AlignmentReport:
        selected = [self.datasets.get(dataset_id) for dataset_id in dataset_ids]
        execution = [item for item in selected if item.instrument_role in _EXECUTION_ROLES]
        if not execution:
            raise ValueError("At least one selected CE/PE execution dataset is required.")
        timeline = sorted(
            {
                candle.timestamp
                for item in selected
                if item.instrument_role is BacktestInstrumentRole.NIFTY_FUTURES_PRIMARY
                for candle in self.datasets.records(item.dataset_id)
            }
            or {
                candle.timestamp
                for item in execution
                for candle in self.datasets.records(item.dataset_id)
            }
        )
        exact_maps = {
            item.dataset_id: {
                candle.timestamp: candle for candle in self.datasets.records(item.dataset_id)
            }
            for item in selected
        }
        timestamps = {
            item.dataset_id: [candle.timestamp for candle in self.datasets.records(item.dataset_id)]
            for item in selected
        }
        missing_execution = 0
        missing_context = 0
        previous_used = 0
        aligned = 0
        for timestamp in timeline:
            row_valid = True
            for item in selected:
                if timestamp in exact_maps[item.dataset_id]:
                    continue
                if item.instrument_role in _EXECUTION_ROLES:
                    missing_execution += 1
                    row_valid = False
                    continue
                earlier = bisect_right(timestamps[item.dataset_id], timestamp)
                if earlier and self.settings.allow_nearest_previous_context_candle:
                    previous_used += 1
                else:
                    missing_context += 1
            aligned += int(row_valid)
        total = len(timeline)
        score = aligned / total * 100 if total else 0
        return AlignmentReport(
            timestamp_alignment_score=round(score, 2),
            total_timestamps=total,
            aligned_timestamps=aligned,
            missing_context_candles=missing_context,
            missing_execution_candles=missing_execution,
            nearest_previous_context_used=previous_used,
            invalid_trade_samples=missing_execution,
            skipped_decision_points=missing_execution,
            alignment_warnings=(
                ["Previous-only context alignment was used."] if previous_used else []
            ),
            alignment_errors=(
                ["Execution candles are missing at one or more decision timestamps."]
                if missing_execution
                else []
            ),
            dataset_time_ranges={
                item.dataset_id: {"start": item.start_time, "end": item.end_time}
                for item in selected
            },
        )

    def exact_candle(self, dataset_id: str, timestamp: datetime) -> CanonicalCandle | None:
        return next(
            (
                candle
                for candle in self.datasets.records(dataset_id)
                if candle.timestamp == timestamp
            ),
            None,
        )
