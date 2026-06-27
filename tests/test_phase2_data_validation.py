from datetime import UTC, datetime, timedelta

from app.settings import Settings
from backend.contracts.schema import FileType, ValidationStatus
from backend.modules.schema.service import SchemaService
from tests.phase2_helpers import confirmed_profile

CANDLE_MAPPING = {
    "Date": "timestamp",
    "Open": "open",
    "High": "high",
    "Low": "low",
    "Close": "close",
    "Volume": "volume",
    "Type": "instrument_type",
}


def validate(rows):
    return SchemaService(Settings()).validate_sample(
        rows,
        confirmed_profile(FileType.CANDLE_DATA, CANDLE_MAPPING),
        FileType.CANDLE_DATA,
        source="test",
    )


def test_missing_close_blocks_backtest() -> None:
    mapping = dict(CANDLE_MAPPING)
    mapping.pop("Close")
    report = SchemaService(Settings()).validate_sample(
        [{"Date": "2026-06-18T09:15:00+05:30", "Open": 1, "High": 2, "Low": 1}],
        confirmed_profile(FileType.CANDLE_DATA, mapping),
        FileType.CANDLE_DATA,
        source="test",
    )
    assert report.status is ValidationStatus.BLOCKED
    assert report.blocks_backtest is True
    assert any(issue.field == "close" for issue in report.errors)


def test_invalid_ohlc_zero_and_negative_prices_fail() -> None:
    report = validate(
        [
            {
                "Date": "2026-06-18T09:15:00+05:30",
                "Open": -1,
                "High": 1,
                "Low": 2,
                "Close": 0,
                "Volume": 10,
                "Type": "INDEX",
            }
        ]
    )
    assert report.status is ValidationStatus.FAILED
    assert report.blocks_backtest is True
    assert {issue.field for issue in report.errors} >= {"open", "close", "ohlc"}


def test_timestamp_parse_unsorted_and_duplicate_detection() -> None:
    bad = validate(
        [{"Date": "not-a-date", "Open": 1, "High": 2, "Low": 1, "Close": 1, "Volume": 1}]
    )
    assert bad.timestamp_summary.parse_error_count == 1
    assert bad.status is ValidationStatus.BLOCKED

    report = validate(
        [
            {
                "Date": "2026-06-18T09:16:00+05:30",
                "Open": 1,
                "High": 2,
                "Low": 1,
                "Close": 1,
                "Volume": 1,
            },
            {
                "Date": "2026-06-18T09:15:00+05:30",
                "Open": 1,
                "High": 2,
                "Low": 1,
                "Close": 1,
                "Volume": 1,
            },
            {
                "Date": "2026-06-18T09:15:00+05:30",
                "Open": 1,
                "High": 2,
                "Low": 1,
                "Close": 1,
                "Volume": 1,
            },
        ]
    )
    assert report.timestamp_summary.unsorted_timestamp_count > 0
    assert report.timestamp_summary.duplicate_timestamp_count > 0


def test_future_timestamp_blocks_historical() -> None:
    future = (datetime.now(UTC) + timedelta(days=1)).isoformat()
    report = validate([{"Date": future, "Open": 1, "High": 2, "Low": 1, "Close": 1, "Volume": 1}])
    assert report.status is ValidationStatus.BLOCKED
    assert report.timestamp_summary.future_timestamp_count == 1


def test_timezone_naive_records_assumption() -> None:
    report = validate(
        [{"Date": "2026-06-18 09:15:00", "Open": 1, "High": 2, "Low": 1, "Close": 1, "Volume": 1}]
    )
    assert report.timestamp_summary.timezone_assumption_used is True
    assert report.assumptions


def test_index_volume_not_applicable_and_futures_warning() -> None:
    index = validate(
        [
            {
                "Date": "2026-06-18T09:15:00+05:30",
                "Open": 1,
                "High": 2,
                "Low": 1,
                "Close": 1,
                "Type": "INDEX",
            }
        ]
    )
    assert any("NOT_APPLICABLE" in issue.message for issue in index.warnings)

    future = validate(
        [
            {
                "Date": "2026-06-18T09:15:00+05:30",
                "Open": 1,
                "High": 2,
                "Low": 1,
                "Close": 1,
                "Type": "FUT",
            }
        ]
    )
    assert any("Volume" in issue.message for issue in future.warnings)


def test_option_missing_bid_ask_quality_penalty() -> None:
    option = validate(
        [
            {
                "Date": "2026-06-18T09:15:00+05:30",
                "Open": 1,
                "High": 2,
                "Low": 1,
                "Close": 1,
                "Volume": 1,
                "Type": "CE",
            }
        ]
    )
    assert any("bid/ask" in issue.message for issue in option.warnings)
    assert option.data_quality_score < 100
