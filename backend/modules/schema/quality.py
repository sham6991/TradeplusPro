"""Deterministic data quality scoring."""

from backend.contracts.schema import QualityLabel, QualityReport


class DataQualityScorer:
    def score(
        self,
        *,
        missing_required: int = 0,
        timestamp_errors: int = 0,
        future_timestamps: int = 0,
        invalid_ohlc: int = 0,
        duplicate_timestamps: int = 0,
        missing_volume: bool = False,
        missing_bid_ask: bool = False,
        low_mapping_count: int = 0,
        timezone_assumption: bool = False,
        unknown_file_type: bool = False,
        unmapped_count: int = 0,
    ) -> QualityReport:
        penalties: dict[str, float] = {}
        penalties["missing_required"] = min(100, missing_required * 50)
        penalties["timestamp_errors"] = min(100, timestamp_errors * 40)
        penalties["future_timestamps"] = 100 if future_timestamps else 0
        penalties["invalid_ohlc"] = min(60, invalid_ohlc * 15)
        penalties["duplicate_timestamps"] = min(20, duplicate_timestamps * 5)
        penalties["missing_volume"] = 10 if missing_volume else 0
        penalties["missing_bid_ask"] = 15 if missing_bid_ask else 0
        penalties["low_mapping"] = min(30, low_mapping_count * 10)
        penalties["timezone_assumption"] = 5 if timezone_assumption else 0
        penalties["unknown_file_type"] = 20 if unknown_file_type else 0
        penalties["unmapped_columns"] = min(15, unmapped_count * 3)
        score = max(0.0, 100 - sum(penalties.values()))
        label = self.label(score)
        critical = bool(missing_required or timestamp_errors or future_timestamps)
        return QualityReport(
            score=score,
            label=label,
            score_breakdown={key: -value for key, value in penalties.items() if value},
            quality_reasons=[key.replace("_", " ") for key, value in penalties.items() if value],
            can_use_for_backtest=not critical and score >= 60,
            can_use_for_paper=False,
            can_use_for_real=False,
        )

    @staticmethod
    def label(score: float) -> QualityLabel:
        if score >= 90:
            return QualityLabel.EXCELLENT
        if score >= 75:
            return QualityLabel.GOOD
        if score >= 60:
            return QualityLabel.USABLE_WITH_WARNINGS
        if score >= 40:
            return QualityLabel.WEAK
        return QualityLabel.UNSAFE
