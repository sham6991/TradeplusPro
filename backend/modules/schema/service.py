"""Facade for canonical schema, mapping, normalization, validation, and gates."""

from typing import Any

from app.settings import Settings
from backend.contracts.common import ModuleStatusSnapshot
from backend.contracts.schema import (
    FileDetectionResult,
    FileType,
    MappingProfile,
    NormalizationResult,
    SchemaRegistrySnapshot,
    SchemaSafetyGateResult,
    SchemaValidationReport,
)
from backend.core.enums import ModuleStatus
from backend.modules.schema.aliases import ALIASES
from backend.modules.schema.detector import CsvFileTypeDetector
from backend.modules.schema.mapper import CsvColumnMapper
from backend.modules.schema.normalizer import CanonicalDataNormalizer
from backend.modules.schema.registry import get_registry
from backend.modules.schema.safety import SchemaSafetyGate
from backend.modules.schema.validator import SchemaValidationEngine


class SchemaService:
    def __init__(self, settings: Settings) -> None:
        self._detector = CsvFileTypeDetector()
        self._mapper = CsvColumnMapper(settings)
        self._normalizer = CanonicalDataNormalizer(settings.default_market_timezone)
        self._validator = SchemaValidationEngine()
        self._safety = SchemaSafetyGate()

    def get_status(self) -> ModuleStatusSnapshot:
        return ModuleStatusSnapshot(
            module="schema",
            status=ModuleStatus.READY,
            message="Canonical schema and validation engine is active.",
        )

    def get_registry(self) -> SchemaRegistrySnapshot:
        return get_registry()

    def get_aliases(self) -> dict[str, list[str]]:
        return ALIASES

    def detect_file_type(
        self,
        columns: list[str],
        filename: str | None = None,
        sample_rows: list[dict[str, Any]] | None = None,
    ) -> FileDetectionResult:
        return self._detector.detect(columns, filename, sample_rows)

    def suggest_mapping(
        self, columns: list[str], file_type: FileType | None = None
    ) -> MappingProfile:
        resolved_type = file_type or self.detect_file_type(columns).file_type
        return self._mapper.suggest(columns, resolved_type)

    def normalize_sample(
        self,
        rows: list[dict[str, Any]],
        mapping_profile: MappingProfile,
        file_type: FileType,
        *,
        source: str = "sample",
        source_file: str | None = None,
    ) -> NormalizationResult:
        return self._normalizer.normalize(
            rows,
            mapping_profile,
            file_type,
            source=source,
            source_file=source_file,
        )

    def validate_sample(
        self,
        rows: list[dict[str, Any]],
        mapping_profile: MappingProfile,
        file_type: FileType,
        *,
        source: str = "sample",
        historical: bool = True,
    ) -> SchemaValidationReport:
        normalized = self.normalize_sample(rows, mapping_profile, file_type, source=source)
        return self._validator.validate(
            normalized.records,
            mapping_profile,
            file_type,
            source=source,
            historical=historical,
            normalization_report=normalized.report,
        )

    def normalize_and_validate(
        self,
        rows: list[dict[str, Any]],
        mapping_profile: MappingProfile,
        file_type: FileType,
        *,
        source: str = "sample",
        source_file: str | None = None,
        historical: bool = True,
    ) -> tuple[NormalizationResult, SchemaValidationReport]:
        normalized = self.normalize_sample(
            rows,
            mapping_profile,
            file_type,
            source=source,
            source_file=source_file,
        )
        validation = self._validator.validate(
            normalized.records,
            mapping_profile,
            file_type,
            source=source,
            historical=historical,
            normalization_report=normalized.report,
        )
        return normalized, validation

    def evaluate_safety_gates(
        self, validation_report: SchemaValidationReport
    ) -> list[SchemaSafetyGateResult]:
        return self._safety.evaluate(validation_report)
