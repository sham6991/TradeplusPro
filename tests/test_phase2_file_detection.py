import pytest

from backend.contracts.schema import FileType
from backend.modules.schema.detector import CsvFileTypeDetector
from backend.modules.schema.exceptions import SchemaEngineError
from backend.modules.schema.parser import SafeCsvPreviewParser


def test_file_type_detection_is_conservative() -> None:
    detector = CsvFileTypeDetector()
    candle = detector.detect(["Date", "Open", "High", "Low", "Close"])
    assert candle.file_type is FileType.CANDLE_DATA
    unknown = detector.detect(["foo", "bar"])
    assert unknown.file_type is FileType.UNKNOWN
    assert unknown.warnings


def test_safe_csv_parser_handles_headers_rows_and_empty_file() -> None:
    headers, rows, warnings = SafeCsvPreviewParser().parse(
        b" Date ,Open,Close\n2026-06-18 09:15:00,100,101\n"
    )
    assert headers == ["Date", "Open", "Close"]
    assert rows[0]["Open"] == "100"
    assert warnings == []
    with pytest.raises(SchemaEngineError, match="empty"):
        SafeCsvPreviewParser().parse(b"")
