"""Phase 6 historical backtesting APIs."""

from fastapi import APIRouter

from backend.api.dependencies import ServiceContainerDependency
from backend.contracts.backtesting import (
    BacktestAlignmentRequest,
    BacktestDatasetRegisterRequest,
    BacktestRunRequest,
)
from backend.core.responses import ApiResponse

router = APIRouter(prefix="/api/backtesting")


def _ok(message: str, data: object = None, warnings: list[str] | None = None) -> ApiResponse:
    return ApiResponse(
        success=True,
        message=f"BACKTEST ONLY: {message}",
        data=data,
        warnings=warnings or [],
    )


def _blocked(error: ValueError) -> ApiResponse:
    return ApiResponse(
        success=False,
        error_code="BACKTEST_ACTION_BLOCKED",
        message=f"BACKTEST ONLY: {error}",
    )


@router.get("/status", response_model=ApiResponse)
def status(container: ServiceContainerDependency) -> ApiResponse:
    result = container.backtesting_service.get_status()
    return _ok(result.message, result.model_dump(mode="json"), result.warnings)


@router.get("/adapters", response_model=ApiResponse)
def adapters(container: ServiceContainerDependency) -> ApiResponse:
    return _ok(
        "Strategy adapter registry. Fixture adapter is TEST_ONLY.",
        container.backtesting_service.list_adapters(),
    )


@router.post("/datasets/register", response_model=ApiResponse)
def register_dataset(
    request: BacktestDatasetRegisterRequest,
    container: ServiceContainerDependency,
) -> ApiResponse:
    try:
        result = container.backtesting_service.register_dataset(request)
    except ValueError as error:
        return _blocked(error)
    return _ok("Canonical historical dataset registered.", result.model_dump(mode="json"))


@router.get("/datasets", response_model=ApiResponse)
def datasets(container: ServiceContainerDependency) -> ApiResponse:
    return _ok(
        "Registered canonical historical datasets.",
        [item.model_dump(mode="json") for item in container.backtesting_service.list_datasets()],
    )


@router.post("/alignment/preview", response_model=ApiResponse)
def alignment_preview(
    request: BacktestAlignmentRequest,
    container: ServiceContainerDependency,
) -> ApiResponse:
    try:
        result = container.backtesting_service.preview_alignment(request)
    except ValueError as error:
        return _blocked(error)
    return _ok("Historical alignment preview.", result.model_dump(mode="json"))


@router.post("/run", response_model=ApiResponse)
def run_backtest(
    request: BacktestRunRequest,
    container: ServiceContainerDependency,
) -> ApiResponse:
    try:
        result = container.backtesting_service.run_backtest(request)
    except ValueError as error:
        return _blocked(error)
    return _ok(
        "Historical run completed; no paper or broker state was touched.",
        container.backtesting_service.get_run_summary(result.session.backtest_id),
        result.session.warnings,
    )


@router.get("/runs", response_model=ApiResponse)
def runs(container: ServiceContainerDependency) -> ApiResponse:
    return _ok("Historical run registry.", container.backtesting_service.list_runs())


@router.get("/runs/{backtest_id}", response_model=ApiResponse)
def run_summary(backtest_id: str, container: ServiceContainerDependency) -> ApiResponse:
    try:
        result = container.backtesting_service.get_run_summary(backtest_id)
    except ValueError as error:
        return _blocked(error)
    return _ok("Historical run summary.", result)


@router.get("/runs/{backtest_id}/trades", response_model=ApiResponse)
def run_trades(backtest_id: str, container: ServiceContainerDependency) -> ApiResponse:
    try:
        records = container.backtesting_service.get_trades(backtest_id)
    except ValueError as error:
        return _blocked(error)
    return _ok("Historical trades.", [item.model_dump(mode="json") for item in records])


@router.get("/runs/{backtest_id}/orders", response_model=ApiResponse)
def run_orders(backtest_id: str, container: ServiceContainerDependency) -> ApiResponse:
    try:
        records = container.backtesting_service.get_orders(backtest_id)
    except ValueError as error:
        return _blocked(error)
    return _ok("Historical orders.", [item.model_dump(mode="json") for item in records])


@router.get("/runs/{backtest_id}/equity-curve", response_model=ApiResponse)
def equity_curve(backtest_id: str, container: ServiceContainerDependency) -> ApiResponse:
    try:
        records = container.backtesting_service.get_equity_curve(backtest_id)
    except ValueError as error:
        return _blocked(error)
    return _ok(
        "Net-P&L equity curve.",
        [item.model_dump(mode="json") for item in records],
    )


@router.get("/runs/{backtest_id}/skipped-setups", response_model=ApiResponse)
def skipped_setups(backtest_id: str, container: ServiceContainerDependency) -> ApiResponse:
    try:
        records = container.backtesting_service.get_skipped_setups(backtest_id)
    except ValueError as error:
        return _blocked(error)
    return _ok(
        "Skipped historical setups.",
        [item.model_dump(mode="json") for item in records],
    )


@router.get("/runs/{backtest_id}/missed-trades", response_model=ApiResponse)
def missed_trades(backtest_id: str, container: ServiceContainerDependency) -> ApiResponse:
    try:
        records = container.backtesting_service.get_missed_trades(backtest_id)
    except ValueError as error:
        return _blocked(error)
    return _ok(
        "Missed historical entries.",
        [item.model_dump(mode="json") for item in records],
    )


@router.get("/runs/{backtest_id}/assumptions", response_model=ApiResponse)
def assumptions(backtest_id: str, container: ServiceContainerDependency) -> ApiResponse:
    try:
        records = container.backtesting_service.get_assumptions(backtest_id)
    except ValueError as error:
        return _blocked(error)
    return _ok(
        "Explicit historical assumptions.",
        [item.model_dump(mode="json") for item in records],
    )


@router.get("/runs/{backtest_id}/reliability", response_model=ApiResponse)
def reliability(backtest_id: str, container: ServiceContainerDependency) -> ApiResponse:
    try:
        result = container.backtesting_service.get_reliability_report(backtest_id)
    except ValueError as error:
        return _blocked(error)
    return _ok(
        "Historical reliability report.",
        result.model_dump(mode="json"),
        result.critical_warnings,
    )


@router.post("/runs/{backtest_id}/export", response_model=ApiResponse)
def export_run(backtest_id: str, container: ServiceContainerDependency) -> ApiResponse:
    try:
        result = container.backtesting_service.export_run(backtest_id)
    except (ValueError, OSError) as error:
        return _blocked(ValueError(str(error)))
    return _ok("Historical reports exported.", result.model_dump(mode="json"), result.warnings)
