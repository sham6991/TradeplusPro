"""Auditable column mapping with confidence and ambiguity handling."""

from difflib import SequenceMatcher

from app.settings import Settings
from backend.contracts.schema import (
    ColumnMappingResult,
    ConfidenceLevel,
    FileType,
    MappingProfile,
    MappingStatus,
)
from backend.modules.schema.aliases import (
    INDICATOR_FIELDS,
    alias_lookup,
    normalize_column_name,
)
from backend.modules.schema.reports import required_fields


class CsvColumnMapper:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._lookup = alias_lookup()

    def suggest(self, columns: list[str], file_type: FileType) -> MappingProfile:
        required = required_fields(file_type)
        results = [self._suggest_one(column, required, file_type) for column in columns]
        warnings: list[str] = []
        targets: dict[str, list[ColumnMappingResult]] = {}
        for result in results:
            if result.suggested_canonical_field:
                targets.setdefault(result.suggested_canonical_field, []).append(result)
        duplicate_raw: set[str] = set()
        for field, candidates in targets.items():
            if len(candidates) > 1:
                warnings.append(
                    f"Multiple raw columns map to {field}: "
                    + ", ".join(candidate.raw_column for candidate in candidates)
                )
                for candidate in candidates:
                    duplicate_raw.add(candidate.raw_column)
        results = [
            item.model_copy(
                update={
                    "auto_mapped": False,
                    "user_confirmation_required": True,
                    "warnings": [
                        *item.warnings,
                        "Duplicate canonical mapping requires confirmation.",
                    ],
                }
            )
            if item.raw_column in duplicate_raw
            else item
            for item in results
        ]

        mapped = {
            item.suggested_canonical_field
            for item in results
            if item.suggested_canonical_field and item.auto_mapped
        }
        missing = sorted(required.difference(mapped))
        found = sorted(required.intersection(mapped))
        if missing:
            status = MappingStatus.INCOMPLETE
        elif any(item.user_confirmation_required for item in results):
            status = MappingStatus.NEEDS_CONFIRMATION
        else:
            status = MappingStatus.COMPLETE
        return MappingProfile(
            file_type=file_type,
            mappings=results,
            required_fields_found=found,
            missing_required_fields=missing,
            warnings=warnings,
            mapping_status=status,
        )

    def _suggest_one(
        self, raw_column: str, required: set[str], file_type: FileType
    ) -> ColumnMappingResult:
        normalized = normalize_column_name(raw_column)
        exact = [field for field, aliases in self._lookup.items() if normalized in aliases]
        warnings: list[str] = []
        field: str | None
        score: float
        if len(exact) == 1:
            field = exact[0]
            score = 100 if normalized == normalize_column_name(field) else 98
            reason = f"Exact alias match for {field}."
        elif len(exact) > 1:
            field = self._resolve_context(exact, file_type)
            score = 82 if field else 40
            reason = "Alias matches multiple canonical fields."
            warnings.append("Ambiguous alias requires file-type-aware confirmation.")
        else:
            field, ratio = self._fuzzy_match(normalized)
            score = round(ratio * 100, 1)
            reason = "Fuzzy alias suggestion." if field else "No safe alias match."

        level = self._level(score)
        indicator = field in INDICATOR_FIELDS if field else False
        ambiguous_price = (
            normalized in {"ltp", "last", "last price"} and file_type is FileType.CANDLE_DATA
        )
        confirmation = (
            field is None
            or level is ConfidenceLevel.LOW
            or (
                level is ConfidenceLevel.MEDIUM
                and self._settings.require_user_confirmation_for_medium_mapping
            )
            or (indicator and self._settings.require_user_confirmation_for_indicator_columns)
            or ambiguous_price
            or len(exact) > 1
        )
        if ambiguous_price:
            warnings.append("LTP used as candle close requires confirmation.")
        if indicator:
            warnings.append("Uploaded indicator columns are not trusted for calculations.")
        auto_mapped = bool(field) and level is ConfidenceLevel.HIGH and not confirmation
        return ColumnMappingResult(
            raw_column=raw_column,
            suggested_canonical_field=field,
            confidence_score=score,
            confidence_level=level,
            required=bool(field and field in required),
            user_confirmation_required=confirmation,
            auto_mapped=auto_mapped,
            reason=reason,
            warnings=warnings,
        )

    def _resolve_context(self, fields: list[str], file_type: FileType) -> str | None:
        if file_type is FileType.CANDLE_DATA and "close" in fields:
            return "close"
        if file_type is FileType.TICK_DATA and "last_price" in fields:
            return "last_price"
        return None

    def _fuzzy_match(self, normalized: str) -> tuple[str | None, float]:
        best_field: str | None = None
        best_ratio = 0.0
        for field, aliases in self._lookup.items():
            ratio = max(SequenceMatcher(None, normalized, alias).ratio() for alias in aliases)
            if ratio > best_ratio:
                best_field, best_ratio = field, ratio
        if best_ratio < 0.7:
            return None, best_ratio
        return best_field, best_ratio

    def _level(self, score: float) -> ConfidenceLevel:
        if score >= self._settings.mapping_high_confidence_threshold:
            return ConfidenceLevel.HIGH
        if score >= self._settings.mapping_medium_confidence_threshold:
            return ConfidenceLevel.MEDIUM
        return ConfidenceLevel.LOW
