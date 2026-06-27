from app.settings import Settings
from backend.contracts.schema import ConfidenceLevel, FileType
from backend.modules.schema.mapper import CsvColumnMapper


def mapper() -> CsvColumnMapper:
    return CsvColumnMapper(Settings())


def by_raw(profile, raw: str):
    return next(item for item in profile.mappings if item.raw_column == raw)


def test_alias_date_to_timestamp_and_ohlc() -> None:
    profile = mapper().suggest(["Date", "Open", "High", "Low", "Close"], FileType.CANDLE_DATA)
    assert by_raw(profile, "Date").suggested_canonical_field == "timestamp"
    assert by_raw(profile, "Date").confidence_level is ConfidenceLevel.HIGH
    assert by_raw(profile, "Date").auto_mapped is True
    assert [
        by_raw(profile, raw).suggested_canonical_field for raw in ("Open", "High", "Low", "Close")
    ] == [
        "open",
        "high",
        "low",
        "close",
    ]


def test_alias_ltp_to_close_warning() -> None:
    item = by_raw(mapper().suggest(["LTP"], FileType.CANDLE_DATA), "LTP")
    assert item.suggested_canonical_field == "close"
    assert item.user_confirmation_required is True
    assert any("LTP" in warning for warning in item.warnings)


def test_indicator_ma20_requires_confirmation() -> None:
    item = by_raw(mapper().suggest(["MA (20,ema,0)"], FileType.CANDLE_DATA), "MA (20,ema,0)")
    assert item.suggested_canonical_field == "ema_20"
    assert item.user_confirmation_required is True
    assert item.auto_mapped is False


def test_low_confidence_mapping_requires_confirmation() -> None:
    item = by_raw(mapper().suggest(["mystery_blob"], FileType.CANDLE_DATA), "mystery_blob")
    assert item.suggested_canonical_field is None
    assert item.confidence_level is ConfidenceLevel.LOW
    assert item.user_confirmation_required is True


def test_duplicate_required_mapping_warns() -> None:
    profile = mapper().suggest(["close", "close_price"], FileType.CANDLE_DATA)
    assert any("Multiple raw columns map to close" in warning for warning in profile.warnings)
    assert all(item.auto_mapped is False for item in profile.mappings)
