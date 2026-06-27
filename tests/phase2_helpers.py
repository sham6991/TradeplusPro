from backend.contracts.schema import (
    ColumnMappingResult,
    ConfidenceLevel,
    FileType,
    MappingProfile,
    MappingStatus,
)


def confirmed_profile(file_type: FileType, mapping: dict[str, str]) -> MappingProfile:
    return MappingProfile(
        file_type=file_type,
        mappings=[
            ColumnMappingResult(
                raw_column=raw,
                suggested_canonical_field=canonical,
                confidence_score=100,
                confidence_level=ConfidenceLevel.HIGH,
                required=True,
                user_confirmation_required=False,
                auto_mapped=True,
                reason="Test-confirmed mapping.",
            )
            for raw, canonical in mapping.items()
        ],
        required_fields_found=list(mapping.values()),
        mapping_status=MappingStatus.COMPLETE,
    )
