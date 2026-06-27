"""Schema validation with no silent assumptions."""

from datetime import datetime
from typing import Any, cast
from uuid import uuid4
from zoneinfo import ZoneInfo

from backend.contracts.schema import (
    ConfidenceLevel,
    FileType,
    MappingProfile,
    NormalizationReport,
    SchemaValidationReport,
    TimestampValidationSummary,
    ValidationIssue,
    ValidationSeverity,
    ValidationStatus,
)
from backend.core.time_utils import utc_now
from backend.modules.schema.quality import DataQualityScorer
from backend.modules.schema.reports import required_fields


class SchemaValidationEngine:
    def __init__(self) -> None:
        self._quality = DataQualityScorer()
        self._market_timezone = ZoneInfo("Asia/Kolkata")

    def validate(
        self,
        records: list[dict[str, Any]],
        mapping_profile: MappingProfile,
        file_type: FileType,
        *,
        source: str,
        historical: bool,
        normalization_report: NormalizationReport,
    ) -> SchemaValidationReport:
        errors: list[ValidationIssue] = []
        warnings: list[ValidationIssue] = []
        assumptions = [
            warning
            for warning in normalization_report.warnings
            if "assumed Asia/Kolkata" in warning
        ]
        normalization_timestamp_errors = sum(
            "timestamp:" in error or "_time:" in error for error in normalization_report.errors
        )
        for error in normalization_report.errors:
            errors.append(
                self._issue(
                    rule="normalization_failure",
                    severity=ValidationSeverity.CRITICAL,
                    message=error,
                )
            )
        required = required_fields(file_type)
        available = {
            item.suggested_canonical_field
            for item in mapping_profile.mappings
            if item.suggested_canonical_field and item.auto_mapped
        }
        missing = sorted(required.difference(available))
        for field in missing:
            errors.append(
                self._issue(
                    field=field,
                    rule="required_field",
                    severity=ValidationSeverity.CRITICAL,
                    message=f"Required field {field} is missing.",
                )
            )
        if file_type is FileType.TICK_DATA and not {
            "instrument_token",
            "tradingsymbol",
        }.intersection(available):
            errors.append(
                self._issue(
                    field="instrument_token|tradingsymbol",
                    rule="tick_identity",
                    severity=ValidationSeverity.CRITICAL,
                    message="Tick data requires instrument_token or tradingsymbol.",
                )
            )

        timestamp_summary = TimestampValidationSummary(
            timezone_status="ASSUMED_ASIA_KOLKATA" if assumptions else "AWARE",
            timezone_assumption_used=bool(assumptions),
            parse_error_count=normalization_timestamp_errors,
        )
        invalid_ohlc = 0
        timestamps: list[tuple[int, datetime]] = []
        for row_number, record in enumerate(records, start=1):
            if file_type is FileType.CANDLE_DATA:
                invalid_ohlc += self._validate_ohlc(record, row_number, errors)
            timestamp = self._record_timestamp(record, file_type)
            if timestamp is None and self._timestamp_required(file_type):
                errors.append(
                    self._issue(
                        row=row_number,
                        field="timestamp",
                        rule="timestamp_parse",
                        severity=ValidationSeverity.CRITICAL,
                        message="Timestamp is missing or could not be parsed.",
                    )
                )
                timestamp_summary = timestamp_summary.model_copy(
                    update={"parse_error_count": timestamp_summary.parse_error_count + 1}
                )
            elif timestamp is not None:
                timestamps.append((row_number, timestamp))
                if historical and timestamp > utc_now().astimezone(self._market_timezone):
                    errors.append(
                        self._issue(
                            row=row_number,
                            field="timestamp",
                            value=timestamp.isoformat(),
                            rule="no_future_historical_timestamp",
                            severity=ValidationSeverity.CRITICAL,
                            message="Future timestamp is not allowed in historical data.",
                        )
                    )
                    timestamp_summary = timestamp_summary.model_copy(
                        update={
                            "future_timestamp_count": (timestamp_summary.future_timestamp_count + 1)
                        }
                    )

        duplicate_count = len(timestamps) - len({value for _, value in timestamps})
        unsorted_count = sum(
            1
            for index in range(1, len(timestamps))
            if timestamps[index][1] < timestamps[index - 1][1]
        )
        if duplicate_count:
            warnings.append(
                self._issue(
                    field="timestamp",
                    rule="duplicate_timestamp",
                    severity=ValidationSeverity.WARNING,
                    message=f"Detected {duplicate_count} duplicate timestamp(s).",
                )
            )
        if unsorted_count:
            warnings.append(
                self._issue(
                    field="timestamp",
                    rule="ascending_timestamp",
                    severity=ValidationSeverity.WARNING,
                    message=f"Detected {unsorted_count} unsorted timestamp transition(s).",
                )
            )
        timestamp_summary = timestamp_summary.model_copy(
            update={
                "duplicate_timestamp_count": duplicate_count,
                "unsorted_timestamp_count": unsorted_count,
            }
        )

        missing_volume, missing_bid_ask = self._optional_data_warnings(records, file_type, warnings)
        self._instrument_execution_checks(records, file_type, errors)
        low_mapping_count = sum(
            item.confidence_level is ConfidenceLevel.LOW for item in mapping_profile.mappings
        )
        quality = self._quality.score(
            missing_required=len(missing),
            timestamp_errors=timestamp_summary.parse_error_count,
            future_timestamps=timestamp_summary.future_timestamp_count,
            invalid_ohlc=invalid_ohlc,
            duplicate_timestamps=duplicate_count,
            missing_volume=missing_volume,
            missing_bid_ask=missing_bid_ask,
            low_mapping_count=low_mapping_count,
            timezone_assumption=bool(assumptions),
            unknown_file_type=file_type is FileType.UNKNOWN,
            unmapped_count=len(normalization_report.unmapped_columns),
        )
        critical = any(issue.severity is ValidationSeverity.CRITICAL for issue in errors)
        if critical:
            status = ValidationStatus.BLOCKED
        elif errors:
            status = ValidationStatus.FAILED
        elif warnings or assumptions:
            status = ValidationStatus.PASSED_WITH_WARNINGS
        else:
            status = ValidationStatus.PASSED
        backtest_allowed = (
            file_type is FileType.CANDLE_DATA
            and not critical
            and not errors
            and quality.can_use_for_backtest
        )
        return SchemaValidationReport(
            validation_id=str(uuid4()),
            source=source,
            file_type=file_type,
            status=status,
            mapping_status=mapping_profile.mapping_status,
            can_use_for_backtest=backtest_allowed,
            can_use_for_paper=False,
            can_use_for_real=False,
            blocks_real_trading=True,
            blocks_paper_trading=True,
            blocks_backtest=not backtest_allowed,
            errors=errors,
            warnings=warnings,
            assumptions=assumptions,
            data_quality_score=quality.score,
            quality_label=quality.label,
            timestamp_summary=timestamp_summary,
            total_rows=normalization_report.total_rows,
            valid_rows=normalization_report.normalized_rows - invalid_ohlc,
            failed_rows=normalization_report.failed_rows + invalid_ohlc,
        )

    def _validate_ohlc(
        self, record: dict[str, Any], row: int, errors: list[ValidationIssue]
    ) -> int:
        values = {field: record.get(field) for field in ("open", "high", "low", "close")}
        invalid = False
        for field, value in values.items():
            if not isinstance(value, (int, float)) or value <= 0:
                errors.append(
                    self._issue(
                        row=row,
                        field=field,
                        value=value,
                        rule="positive_numeric_ohlc",
                        severity=ValidationSeverity.ERROR,
                        message=f"{field} must be numeric and greater than zero.",
                    )
                )
                invalid = True
        if all(isinstance(value, (int, float)) for value in values.values()):
            open_, high, low, close = (
                float(cast("float", values["open"])),
                float(cast("float", values["high"])),
                float(cast("float", values["low"])),
                float(cast("float", values["close"])),
            )
            rules = [
                (high >= open_, "high >= open"),
                (high >= close, "high >= close"),
                (low <= open_, "low <= open"),
                (low <= close, "low <= close"),
                (high >= low, "high >= low"),
            ]
            for passed, rule in rules:
                if not passed:
                    errors.append(
                        self._issue(
                            row=row,
                            field="ohlc",
                            value=values,
                            rule=rule,
                            severity=ValidationSeverity.ERROR,
                            message=f"Invalid OHLC relationship: {rule}.",
                        )
                    )
                    invalid = True
        return int(invalid)

    def _optional_data_warnings(
        self,
        records: list[dict[str, Any]],
        file_type: FileType,
        warnings: list[ValidationIssue],
    ) -> tuple[bool, bool]:
        if file_type is not FileType.CANDLE_DATA or not records:
            return False, False
        instrument_types = {str(row.get("instrument_type", "")).upper() for row in records}
        missing_volume = all(row.get("volume") in (None, "") for row in records)
        missing_bid_ask = False
        if missing_volume and instrument_types.intersection({"FUT", "CE", "PE", "OPTION"}):
            warnings.append(
                self._issue(
                    field="volume",
                    rule="derivative_volume_recommended",
                    severity=ValidationSeverity.WARNING,
                    message="Volume is strongly recommended for futures/options data.",
                )
            )
        elif missing_volume and instrument_types.intersection({"INDEX", "INDICES"}):
            warnings.append(
                self._issue(
                    field="volume",
                    rule="index_volume_not_applicable",
                    severity=ValidationSeverity.INFO,
                    message="Volume is NOT_APPLICABLE for index candles.",
                )
            )
            missing_volume = False
        if instrument_types.intersection({"CE", "PE", "OPTION"}):
            missing_bid_ask = all(
                row.get("best_bid") is None or row.get("best_ask") is None for row in records
            )
            if missing_bid_ask:
                warnings.append(
                    self._issue(
                        field="best_bid,best_ask",
                        rule="option_execution_depth",
                        severity=ValidationSeverity.WARNING,
                        message="Option data lacks bid/ask and is unsafe for execution simulation.",
                    )
                )
        return missing_volume, missing_bid_ask

    def _instrument_execution_checks(
        self,
        records: list[dict[str, Any]],
        file_type: FileType,
        errors: list[ValidationIssue],
    ) -> None:
        if file_type is not FileType.INSTRUMENT_MASTER:
            return
        for field in ("tick_size", "lot_size"):
            if any(row.get(field) in (None, "", 0) for row in records):
                errors.append(
                    self._issue(
                        field=field,
                        rule="execution_metadata_required",
                        severity=ValidationSeverity.ERROR,
                        message=f"Missing {field} blocks paper and real execution.",
                    )
                )
        if any(
            str(row.get("instrument_type", "")).upper() in {"FUT", "CE", "PE"}
            and not row.get("expiry")
            for row in records
        ):
            errors.append(
                self._issue(
                    field="expiry",
                    rule="derivative_expiry_required",
                    severity=ValidationSeverity.ERROR,
                    message="Derivative instrument metadata requires expiry.",
                )
            )

    @staticmethod
    def _record_timestamp(record: dict[str, Any], file_type: FileType) -> datetime | None:
        candidates = (
            ("timestamp",)
            if file_type is FileType.CANDLE_DATA
            else ("exchange_timestamp", "local_received_timestamp")
            if file_type is FileType.TICK_DATA
            else ("entry_time",)
            if file_type is FileType.TRADE_RESULT_DATA
            else ()
        )
        for field in candidates:
            value = record.get(field)
            if isinstance(value, datetime):
                return value
        return None

    @staticmethod
    def _timestamp_required(file_type: FileType) -> bool:
        return file_type in {
            FileType.CANDLE_DATA,
            FileType.TICK_DATA,
            FileType.TRADE_RESULT_DATA,
        }

    @staticmethod
    def _issue(
        *,
        rule: str,
        severity: ValidationSeverity,
        message: str,
        row: int | None = None,
        field: str | None = None,
        value: Any | None = None,
    ) -> ValidationIssue:
        return ValidationIssue(
            row_number=row,
            field=field,
            value=value,
            rule_failed=rule,
            severity=severity,
            message=message,
        )
