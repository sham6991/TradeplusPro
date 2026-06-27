from backend.contracts.schema import FileType
from backend.modules.schema.normalizer import CanonicalDataNormalizer
from tests.phase2_helpers import confirmed_profile


def test_normalization_converts_values_and_retains_unknown_columns() -> None:
    profile = confirmed_profile(
        FileType.CANDLE_DATA,
        {"Date": "timestamp", "Open": "open", "High": "high", "Low": "low", "Close": "close"},
    )
    result = CanonicalDataNormalizer().normalize(
        [
            {
                "Date": "2026-06-18 09:15:00",
                "Open": "100",
                "High": "105",
                "Low": "99",
                "Close": "103",
                "Vendor Note": "kept",
            }
        ],
        profile,
        FileType.CANDLE_DATA,
        source="test",
        source_file="sample.csv",
    )
    record = result.records[0]
    assert record["open"] == 100.0
    assert record["timestamp"].tzinfo is not None
    assert record["raw_extra_fields"] == {"Vendor Note": "kept"}
    assert "Vendor Note" in result.report.unmapped_columns
    assert any("assumed Asia/Kolkata" in warning for warning in result.report.warnings)


def test_normalization_reports_failed_numeric_row() -> None:
    profile = confirmed_profile(
        FileType.CANDLE_DATA,
        {"Date": "timestamp", "Open": "open", "High": "high", "Low": "low", "Close": "close"},
    )
    result = CanonicalDataNormalizer().normalize(
        [{"Date": "2026-06-18 09:15:00", "Open": "bad", "High": 1, "Low": 1, "Close": 1}],
        profile,
        FileType.CANDLE_DATA,
        source="test",
    )
    assert result.report.failed_rows == 1
    assert result.records == []
