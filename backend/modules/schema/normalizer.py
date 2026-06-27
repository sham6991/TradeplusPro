"""Canonical row normalization with explicit assumptions and retained extras."""

from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

from backend.contracts.schema import (
    FileType,
    MappingProfile,
    NormalizationReport,
    NormalizationResult,
    ValidationStatus,
)

_NUMERIC_FLOATS = {
    "open",
    "high",
    "low",
    "close",
    "last_price",
    "best_bid",
    "best_ask",
    "spread",
    "spread_percent",
    "strike",
    "tick_size",
    "price",
    "trigger_price",
    "average_price",
    "gross_pnl",
    "charges",
    "net_pnl",
}
_NUMERIC_INTS = {
    "volume",
    "volume_traded",
    "oi",
    "oi_day_high",
    "oi_day_low",
    "instrument_token",
    "exchange_token",
    "lot_size",
    "quantity",
    "filled_quantity",
    "pending_quantity",
    "cancelled_quantity",
}
_TIMESTAMPS = {
    "timestamp",
    "exchange_timestamp",
    "local_received_timestamp",
    "last_trade_time",
    "entry_time",
    "exit_time",
}


class CanonicalDataNormalizer:
    def __init__(self, timezone_name: str = "Asia/Kolkata") -> None:
        self._timezone = ZoneInfo(timezone_name)

    def normalize(
        self,
        rows: list[dict[str, Any]],
        mapping_profile: MappingProfile,
        file_type: FileType,
        *,
        source: str,
        source_file: str | None = None,
    ) -> NormalizationResult:
        mapping = mapping_profile.confirmed_mapping()
        normalized: list[dict[str, Any]] = []
        errors: list[str] = []
        warnings: list[str] = []
        all_columns = {key for row in rows for key in row}
        unmapped = sorted(all_columns.difference(mapping))
        for row_number, raw in enumerate(rows, start=1):
            record: dict[str, Any] = {
                "schema_version": mapping_profile.schema_version,
                "source": source,
                "source_file": source_file,
                "mapping_confidence": self._mapping_confidence(mapping_profile),
                "raw_extra_fields": {key: raw[key] for key in unmapped if key in raw},
            }
            try:
                for raw_column, canonical in mapping.items():
                    if raw_column in raw:
                        if canonical in _TIMESTAMPS and self._is_naive_timestamp(raw[raw_column]):
                            warning = (
                                f"Row {row_number}: timezone-naive {canonical} "
                                "assumed Asia/Kolkata."
                            )
                            if warning not in warnings:
                                warnings.append(warning)
                        try:
                            record[canonical] = self._convert(canonical, raw[raw_column])
                        except (TypeError, ValueError) as error:
                            raise ValueError(f"{canonical}: {error}") from error
                normalized.append(record)
            except (TypeError, ValueError) as error:
                errors.append(f"Row {row_number}: {error}")
        if unmapped:
            warnings.append("Unknown columns were retained in raw_extra_fields.")
        status = ValidationStatus.PASSED if not errors else ValidationStatus.FAILED
        return NormalizationResult(
            records=normalized,
            report=NormalizationReport(
                source=source,
                source_file=source_file,
                file_type=file_type,
                validation_status=status,
                mapping_status=mapping_profile.mapping_status,
                total_rows=len(rows),
                normalized_rows=len(normalized),
                failed_rows=len(rows) - len(normalized),
                unmapped_columns=unmapped,
                mapping_profile=mapping_profile,
                warnings=warnings,
                errors=errors,
            ),
        )

    def _convert(self, field: str, value: Any) -> Any:
        if value is None or (isinstance(value, str) and not value.strip()):
            return None
        if field in _NUMERIC_FLOATS:
            return float(value)
        if field in _NUMERIC_INTS:
            return int(float(value))
        if field in _TIMESTAMPS:
            parsed = self.parse_timestamp(value)
            return parsed
        return value.strip() if isinstance(value, str) else value

    def parse_timestamp(self, value: Any) -> datetime:
        if isinstance(value, datetime):
            parsed = value
        elif isinstance(value, str):
            text = value.strip().replace("Z", "+00:00")
            parsed = datetime.fromisoformat(text)
        else:
            raise ValueError(f"Unsupported timestamp value {value!r}")
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=self._timezone)
        return parsed.astimezone(self._timezone)

    @staticmethod
    def _is_naive_timestamp(value: Any) -> bool:
        if isinstance(value, datetime):
            return value.tzinfo is None
        if isinstance(value, str):
            try:
                parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
            except ValueError:
                return False
            return parsed.tzinfo is None
        return False

    @staticmethod
    def _mapping_confidence(profile: MappingProfile) -> float:
        mapped = [item.confidence_score for item in profile.mappings if item.auto_mapped]
        return round(sum(mapped) / len(mapped), 2) if mapped else 0
