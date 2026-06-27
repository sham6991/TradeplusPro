"""Developer-safe canonical schema and sample validation APIs."""

from fastapi import APIRouter

from backend.api.dependencies import ServiceContainerDependency
from backend.contracts.schema import (
    SCHEMA_VERSION,
    DetectFileTypeRequest,
    NormalizeSampleRequest,
    SuggestMappingRequest,
    ValidateSampleRequest,
)
from backend.core.responses import ApiResponse

router = APIRouter(prefix="/api/schema")


@router.get("/registry", response_model=ApiResponse)
def get_registry(container: ServiceContainerDependency) -> ApiResponse:
    return ApiResponse(
        success=True,
        message="Canonical schema registry.",
        data=container.schema_service.get_registry().model_dump(mode="json"),
    )


@router.get("/aliases", response_model=ApiResponse)
def get_aliases(container: ServiceContainerDependency) -> ApiResponse:
    return ApiResponse(
        success=True,
        message="Canonical column alias dictionary.",
        data={
            "schema_version": SCHEMA_VERSION,
            "aliases": container.schema_service.get_aliases(),
        },
    )


@router.post("/detect-file-type", response_model=ApiResponse)
def detect_file_type(
    request: DetectFileTypeRequest, container: ServiceContainerDependency
) -> ApiResponse:
    result = container.schema_service.detect_file_type(
        request.columns, request.filename, request.sample_rows
    )
    return ApiResponse(
        success=True,
        message="File type detection completed without silent guessing.",
        data=result.model_dump(mode="json"),
        warnings=result.warnings,
    )


@router.post("/suggest-mapping", response_model=ApiResponse)
def suggest_mapping(
    request: SuggestMappingRequest, container: ServiceContainerDependency
) -> ApiResponse:
    profile = container.schema_service.suggest_mapping(request.columns, request.file_type)
    return ApiResponse(
        success=True,
        message="Mapping suggestions generated.",
        data=profile.model_dump(mode="json"),
        warnings=profile.warnings,
    )


@router.post("/validate-sample", response_model=ApiResponse)
def validate_sample(
    request: ValidateSampleRequest, container: ServiceContainerDependency
) -> ApiResponse:
    report = container.schema_service.validate_sample(
        request.rows,
        request.mapping_profile,
        request.file_type,
        source=request.source,
        historical=request.historical,
    )
    gates = container.schema_service.evaluate_safety_gates(report)
    return ApiResponse(
        success=not report.blocks_backtest,
        message="Sample validation completed.",
        error_code="SCHEMA_BLOCKED" if report.blocks_backtest else None,
        data={
            "validation_report": report.model_dump(mode="json"),
            "safety_gates": [gate.model_dump(mode="json") for gate in gates],
        },
        warnings=[issue.message for issue in report.warnings],
    )


@router.post("/normalize-sample", response_model=ApiResponse)
def normalize_sample(
    request: NormalizeSampleRequest, container: ServiceContainerDependency
) -> ApiResponse:
    normalized, validation = container.schema_service.normalize_and_validate(
        request.rows,
        request.mapping_profile,
        request.file_type,
        source=request.source,
        source_file=request.source_file,
        historical=request.historical,
    )
    gates = container.schema_service.evaluate_safety_gates(validation)
    return ApiResponse(
        success=not validation.blocks_backtest,
        message="Sample normalization and validation completed.",
        error_code="SCHEMA_BLOCKED" if validation.blocks_backtest else None,
        data={
            "normalized_preview": normalized.records,
            "normalization_report": normalized.report.model_dump(mode="json"),
            "validation_report": validation.model_dump(mode="json"),
            "safety_gates": [gate.model_dump(mode="json") for gate in gates],
        },
        warnings=[
            *normalized.report.warnings,
            *(issue.message for issue in validation.warnings),
        ],
    )
