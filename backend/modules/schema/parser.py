"""Bounded text-only CSV preview parser."""

import csv
import io
from typing import Any

from backend.modules.schema.exceptions import SchemaEngineError


class SafeCsvPreviewParser:
    def __init__(self, max_bytes: int = 1_000_000, max_rows: int = 100) -> None:
        self._max_bytes = max_bytes
        self._max_rows = max_rows

    def parse(self, content: bytes) -> tuple[list[str], list[dict[str, Any]], list[str]]:
        if len(content) > self._max_bytes:
            raise SchemaEngineError("CSV preview exceeds the Phase 2 size limit.")
        text = self._decode(content)
        if not text.strip():
            raise SchemaEngineError("CSV file is empty.")
        reader = csv.reader(io.StringIO(text))
        try:
            raw_headers = next(reader)
        except StopIteration as error:
            raise SchemaEngineError("CSV file has no headers.") from error
        headers = [header.strip() for header in raw_headers]
        if any(not header for header in headers):
            raise SchemaEngineError("CSV contains an empty header.")
        warnings: list[str] = []
        if len(headers) != len(set(headers)):
            warnings.append("Duplicate CSV headers detected; mapping confirmation is required.")
        rows: list[dict[str, Any]] = []
        for values in reader:
            if len(rows) >= self._max_rows:
                warnings.append("Preview row limit reached.")
                break
            rows.append(
                {
                    header: values[index] if index < len(values) else None
                    for index, header in enumerate(headers)
                }
            )
        if not rows:
            warnings.append("CSV contains headers only.")
        return headers, rows, warnings

    @staticmethod
    def _decode(content: bytes) -> str:
        for encoding in ("utf-8-sig", "utf-8", "cp1252"):
            try:
                return content.decode(encoding)
            except UnicodeDecodeError:
                continue
        raise SchemaEngineError("CSV encoding is unsupported.")
