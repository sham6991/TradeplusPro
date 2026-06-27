"""Canonical in-memory historical dataset registry."""

from __future__ import annotations

from uuid import uuid4

from app.settings import Settings
from backend.contracts.backtesting import (
    BacktestDataset,
    BacktestDatasetRegisterRequest,
    BacktestDataSourceType,
    CanonicalCandle,
)


class BacktestDatasetManager:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._datasets: dict[str, BacktestDataset] = {}
        self._records: dict[str, tuple[CanonicalCandle, ...]] = {}

    def register(self, request: BacktestDatasetRegisterRequest) -> BacktestDataset:
        if request.file_type != "CANDLE_DATA":
            raise ValueError("Only canonical CANDLE_DATA is supported in Phase 6.")
        if request.schema_version != "tradeplus_canonical_v1":
            raise ValueError("Dataset schema version is not canonical.")
        if request.source is BacktestDataSourceType.ZERODHA_HISTORICAL:
            raise ValueError(
                "ZERODHA_HISTORICAL is disabled in this release; "
                "import canonical candles instead."
            )
        ordered = tuple(sorted(request.records, key=lambda candle: candle.timestamp))
        if len({item.timestamp for item in ordered}) != len(ordered):
            raise ValueError("Canonical candle timestamps must be unique per dataset.")
        for candle in ordered:
            if candle.high < max(candle.open, candle.close, candle.low):
                raise ValueError("Canonical candle has invalid high price.")
            if candle.low > min(candle.open, candle.close, candle.high):
                raise ValueError("Canonical candle has invalid low price.")
            if candle.tradingsymbol != request.tradingsymbol:
                raise ValueError("Candle tradingsymbol does not match dataset metadata.")
        dataset_id = request.dataset_id or f"DATASET_{uuid4().hex[:12]}"
        dataset = BacktestDataset(
            dataset_id=dataset_id,
            file_name=request.file_name,
            file_type=request.file_type,
            instrument_role=request.instrument_role,
            instrument_token=request.instrument_token,
            tradingsymbol=request.tradingsymbol,
            exchange=request.exchange,
            segment=request.segment,
            instrument_type=request.instrument_type,
            timeframe=request.timeframe,
            row_count=len(ordered),
            start_time=ordered[0].timestamp,
            end_time=ordered[-1].timestamp,
            schema_version=request.schema_version,
            mapping_profile_id=request.mapping_profile_id,
            validation_report_id=request.validation_report_id,
            data_quality_score=request.data_quality_score,
            source=request.source,
            normalized_records_count=len(ordered),
            lot_size=request.lot_size,
            tick_size=request.tick_size,
            expiry=request.expiry,
            strike=request.strike,
        )
        self._datasets[dataset_id] = dataset
        self._records[dataset_id] = ordered
        return dataset

    def list(self) -> list[BacktestDataset]:
        return list(self._datasets.values())

    def get(self, dataset_id: str) -> BacktestDataset:
        try:
            return self._datasets[dataset_id]
        except KeyError as error:
            raise ValueError(f"Unknown backtest dataset: {dataset_id}") from error

    def records(self, dataset_id: str) -> tuple[CanonicalCandle, ...]:
        self.get(dataset_id)
        return self._records[dataset_id]
