from backend.contracts.schema import QualityLabel
from backend.modules.schema.quality import DataQualityScorer


def test_data_quality_excellent() -> None:
    report = DataQualityScorer().score()
    assert report.score == 100
    assert report.label is QualityLabel.EXCELLENT
    assert report.can_use_for_backtest is True


def test_data_quality_weak() -> None:
    report = DataQualityScorer().score(
        invalid_ohlc=2,
        duplicate_timestamps=2,
        missing_volume=True,
        missing_bid_ask=True,
        low_mapping_count=1,
        timezone_assumption=True,
        unmapped_count=2,
    )
    assert report.score < 60
    assert report.label in {QualityLabel.WEAK, QualityLabel.UNSAFE}


def test_critical_quality_is_unsafe_and_blocked() -> None:
    report = DataQualityScorer().score(missing_required=1, timestamp_errors=1)
    assert report.label is QualityLabel.UNSAFE
    assert report.can_use_for_backtest is False
