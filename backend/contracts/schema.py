"""Phase 2 canonical schema, mapping, validation, and quality contracts."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Any

from pydantic import Field

from backend.contracts.common import ContractModel
from backend.core.time_utils import utc_now

SCHEMA_VERSION = "tradeplus_canonical_v1"


class SchemaCategory(StrEnum):
    CANDLE = "CANDLE"
    TICK = "TICK"
    INSTRUMENT = "INSTRUMENT"
    ORDER = "ORDER"
    TRADE_RESULT = "TRADE_RESULT"
    INDICATOR = "INDICATOR"
    METADATA = "METADATA"


class FileType(StrEnum):
    CANDLE_DATA = "CANDLE_DATA"
    TICK_DATA = "TICK_DATA"
    INSTRUMENT_MASTER = "INSTRUMENT_MASTER"
    ORDER_DATA = "ORDER_DATA"
    TRADE_RESULT_DATA = "TRADE_RESULT_DATA"
    FII_DII_DATA = "FII_DII_DATA"
    UNKNOWN = "UNKNOWN"


class ConfidenceLevel(StrEnum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class ValidationStatus(StrEnum):
    PASSED = "PASSED"
    PASSED_WITH_WARNINGS = "PASSED_WITH_WARNINGS"
    FAILED = "FAILED"
    BLOCKED = "BLOCKED"


class MappingStatus(StrEnum):
    COMPLETE = "COMPLETE"
    NEEDS_CONFIRMATION = "NEEDS_CONFIRMATION"
    INCOMPLETE = "INCOMPLETE"


class ValidationSeverity(StrEnum):
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class QualityLabel(StrEnum):
    EXCELLENT = "EXCELLENT"
    GOOD = "GOOD"
    USABLE_WITH_WARNINGS = "USABLE_WITH_WARNINGS"
    WEAK = "WEAK"
    UNSAFE = "UNSAFE"


class CanonicalFieldDefinition(ContractModel):
    field_name: str
    display_name: str
    category: SchemaCategory
    data_type: str
    required_for: list[str] = Field(default_factory=list)
    optional_for: list[str] = Field(default_factory=list)
    description: str
    allowed_values: list[Any] = Field(default_factory=list)
    aliases: list[str] = Field(default_factory=list)
    validation_rule: str | None = None
    unit: str | None = None
    example_value: Any | None = None
    introduced_in_schema_version: str = SCHEMA_VERSION
    deprecated: bool = False
    sensitive: bool = False
    notes: list[str] = Field(default_factory=list)


class SchemaRegistrySnapshot(ContractModel):
    schema_version: str = SCHEMA_VERSION
    generated_at: datetime = Field(default_factory=utc_now)
    source: str = "Tradeplus Pro"
    validation_status: ValidationStatus = ValidationStatus.PASSED
    mapping_status: MappingStatus = MappingStatus.COMPLETE
    categories: dict[SchemaCategory, list[str]]
    fields: list[CanonicalFieldDefinition]


class ColumnMappingResult(ContractModel):
    raw_column: str
    suggested_canonical_field: str | None = None
    confidence_score: float = 0
    confidence_level: ConfidenceLevel = ConfidenceLevel.LOW
    required: bool = False
    user_confirmation_required: bool = True
    auto_mapped: bool = False
    reason: str
    warnings: list[str] = Field(default_factory=list)


class MappingProfile(ContractModel):
    schema_version: str = SCHEMA_VERSION
    generated_at: datetime = Field(default_factory=utc_now)
    source: str = "mapping_assistant"
    validation_status: ValidationStatus = ValidationStatus.PASSED
    file_type: FileType
    mappings: list[ColumnMappingResult]
    required_fields_found: list[str] = Field(default_factory=list)
    missing_required_fields: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    mapping_status: MappingStatus

    def confirmed_mapping(self) -> dict[str, str]:
        return {
            item.raw_column: item.suggested_canonical_field
            for item in self.mappings
            if item.suggested_canonical_field and item.auto_mapped
        }


class FileDetectionResult(ContractModel):
    schema_version: str = SCHEMA_VERSION
    generated_at: datetime = Field(default_factory=utc_now)
    source: str = "file_type_detector"
    validation_status: ValidationStatus = ValidationStatus.PASSED
    mapping_status: MappingStatus = MappingStatus.NEEDS_CONFIRMATION
    file_type: FileType
    confidence_score: float
    reason: str
    detected_columns: list[str]
    required_fields_found: list[str] = Field(default_factory=list)
    missing_required_fields: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class ValidationIssue(ContractModel):
    row_number: int | None = None
    field: str | None = None
    value: Any | None = None
    rule_failed: str
    severity: ValidationSeverity
    message: str


class TimestampValidationSummary(ContractModel):
    timezone_status: str = "UNKNOWN"
    timezone_assumption_used: bool = False
    duplicate_timestamp_count: int = 0
    unsorted_timestamp_count: int = 0
    future_timestamp_count: int = 0
    parse_error_count: int = 0


class QualityReport(ContractModel):
    score: float = Field(ge=0, le=100)
    label: QualityLabel
    score_breakdown: dict[str, float] = Field(default_factory=dict)
    quality_reasons: list[str] = Field(default_factory=list)
    can_use_for_backtest: bool
    can_use_for_paper: bool
    can_use_for_real: bool


class SchemaValidationReport(ContractModel):
    validation_id: str
    schema_version: str = SCHEMA_VERSION
    generated_at: datetime = Field(default_factory=utc_now)
    source: str
    file_type: FileType
    status: ValidationStatus
    mapping_status: MappingStatus
    can_use_for_backtest: bool
    can_use_for_paper: bool
    can_use_for_real: bool
    blocks_real_trading: bool = True
    blocks_paper_trading: bool = True
    blocks_backtest: bool
    errors: list[ValidationIssue] = Field(default_factory=list)
    warnings: list[ValidationIssue] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    data_quality_score: float = Field(ge=0, le=100)
    quality_label: QualityLabel
    timestamp_summary: TimestampValidationSummary = Field(
        default_factory=TimestampValidationSummary
    )
    total_rows: int = 0
    valid_rows: int = 0
    failed_rows: int = 0


class NormalizationReport(ContractModel):
    schema_version: str = SCHEMA_VERSION
    generated_at: datetime = Field(default_factory=utc_now)
    source: str
    source_file: str | None = None
    file_type: FileType
    validation_status: ValidationStatus
    mapping_status: MappingStatus
    total_rows: int
    normalized_rows: int
    failed_rows: int
    unmapped_columns: list[str] = Field(default_factory=list)
    mapping_profile: MappingProfile
    warnings: list[str] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)


class NormalizationResult(ContractModel):
    records: list[dict[str, Any]]
    report: NormalizationReport


class SchemaSafetyGateResult(ContractModel):
    gate_name: str
    allowed: bool
    blocked_modes: list[str] = Field(default_factory=list)
    block_reasons: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    required_user_confirmations: list[str] = Field(default_factory=list)


class DetectFileTypeRequest(ContractModel):
    columns: list[str]
    filename: str | None = None
    sample_rows: list[dict[str, Any]] = Field(default_factory=list)


class SuggestMappingRequest(ContractModel):
    columns: list[str]
    file_type: FileType | None = None


class ValidateSampleRequest(ContractModel):
    file_type: FileType
    mapping_profile: MappingProfile
    rows: list[dict[str, Any]]
    source: str = "api_sample"
    historical: bool = True


class NormalizeSampleRequest(ValidateSampleRequest):
    source_file: str | None = None
