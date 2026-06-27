"""PAPER-only account, order simulation, readiness, and report APIs."""

from fastapi import APIRouter, Query

from backend.api.dependencies import ServiceContainerDependency
from backend.contracts.paper_account import (
    PaperBalanceResetRequest,
    PaperSessionCloseRequest,
)
from backend.contracts.paper_orders import (
    PaperFillCheckRequest,
    PaperOrderCancelRequest,
    PaperOrderModifyRequest,
    PaperOrderRequest,
)
from backend.contracts.paper_reports import PaperExportRequest, PaperStressTestRequest
from backend.core.responses import ApiResponse

router = APIRouter(prefix="/api/paper")


def _ok(message: str, data: object = None, warnings: list[str] | None = None) -> ApiResponse:
    return ApiResponse(
        success=True,
        message=f"PAPER ONLY: {message}",
        data=data,
        warnings=warnings or [],
    )


def _blocked(error: ValueError) -> ApiResponse:
    return ApiResponse(
        success=False,
        error_code="PAPER_ACTION_BLOCKED",
        message=f"PAPER ONLY: {error}",
    )


@router.get("/status", response_model=ApiResponse)
def status(container: ServiceContainerDependency) -> ApiResponse:
    snapshot = container.paper_broker_service.get_status()
    return _ok(
        snapshot.message,
        snapshot.model_dump(mode="json"),
        snapshot.warnings,
    )


@router.get("/account", response_model=ApiResponse)
def account(container: ServiceContainerDependency) -> ApiResponse:
    return _ok(
        "Virtual account snapshot.",
        container.paper_broker_service.get_account().model_dump(mode="json"),
    )


@router.post("/account/reset", response_model=ApiResponse)
def reset_account(
    request: PaperBalanceResetRequest, container: ServiceContainerDependency
) -> ApiResponse:
    try:
        result = container.paper_broker_service.reset_account(
            request.initial_balance, request.reason, request.confirmation
        )
    except ValueError as error:
        return _blocked(error)
    return _ok("Virtual balance reset and new session created.", result.model_dump(mode="json"))


@router.get("/session", response_model=ApiResponse)
def session(container: ServiceContainerDependency) -> ApiResponse:
    result = container.paper_broker_service.get_session()
    return _ok(
        "Paper session snapshot.",
        result.model_dump(mode="json") if result else None,
    )


@router.post("/session/close", response_model=ApiResponse)
def close_session(
    request: PaperSessionCloseRequest, container: ServiceContainerDependency
) -> ApiResponse:
    try:
        result = container.paper_broker_service.close_session(request.confirmation)
    except ValueError as error:
        return _blocked(error)
    return _ok("Paper session closed.", result.model_dump(mode="json"))


@router.get("/ledger", response_model=ApiResponse)
def ledger(
    container: ServiceContainerDependency,
    limit: int = Query(default=100, ge=1, le=1000),
) -> ApiResponse:
    records = container.paper_broker_service.get_ledger()[-limit:]
    return _ok(
        "Virtual ledger entries.",
        [record.model_dump(mode="json") for record in records],
    )


@router.get("/orders", response_model=ApiResponse)
def orders(container: ServiceContainerDependency) -> ApiResponse:
    return _ok(
        "Paper orders.",
        [record.model_dump(mode="json") for record in container.paper_broker_service.get_orders()],
    )


@router.get("/trades", response_model=ApiResponse)
def trades(container: ServiceContainerDependency) -> ApiResponse:
    return _ok(
        "Paper trades.",
        [record.model_dump(mode="json") for record in container.paper_broker_service.get_trades()],
    )


@router.post("/orders/submit", response_model=ApiResponse)
def submit_order(request: PaperOrderRequest, container: ServiceContainerDependency) -> ApiResponse:
    try:
        result = container.paper_broker_service.submit_paper_order(request)
    except ValueError as error:
        return _blocked(error)
    return _ok(
        "Order was handled only by the virtual broker simulator.",
        result.model_dump(mode="json"),
    )


@router.post("/orders/cancel", response_model=ApiResponse)
def cancel_order(
    request: PaperOrderCancelRequest, container: ServiceContainerDependency
) -> ApiResponse:
    try:
        result = container.paper_broker_service.cancel_paper_order(request)
    except ValueError as error:
        return _blocked(error)
    return _ok("Virtual order cancelled.", result.model_dump(mode="json"))


@router.post("/orders/modify", response_model=ApiResponse)
def modify_order(
    request: PaperOrderModifyRequest, container: ServiceContainerDependency
) -> ApiResponse:
    try:
        result = container.paper_broker_service.modify_paper_order(request)
    except ValueError as error:
        return _blocked(error)
    return _ok("Virtual order modified.", result.model_dump(mode="json"))


@router.post("/orders/process", response_model=ApiResponse)
def process_orders(container: ServiceContainerDependency) -> ApiResponse:
    records = container.paper_broker_service.manager.process_open_orders()
    return _ok(
        "Open virtual orders checked against latest canonical ticks.",
        [record.model_dump(mode="json") for record in records],
    )


@router.post("/simulate/fill-check", response_model=ApiResponse)
def fill_check(
    request: PaperFillCheckRequest, container: ServiceContainerDependency
) -> ApiResponse:
    result = container.paper_broker_service.simulate_fill_check(request)
    return _ok(
        "Non-persistent fill simulation completed; no broker order was created.",
        result.model_dump(mode="json"),
    )


@router.post("/replay/start", response_model=ApiResponse)
def replay_start(container: ServiceContainerDependency) -> ApiResponse:
    try:
        result = container.paper_broker_service.run_replay()
    except (ValueError, RuntimeError) as error:
        return _blocked(ValueError(str(error)))
    return _ok("Paper replay source started.", result)


@router.post("/replay/stop", response_model=ApiResponse)
def replay_stop(container: ServiceContainerDependency) -> ApiResponse:
    return _ok("Paper replay source stopped.", container.paper_broker_service.stop_replay())


@router.post("/stress-test/run", response_model=ApiResponse)
def stress_test(
    request: PaperStressTestRequest, container: ServiceContainerDependency
) -> ApiResponse:
    result = container.paper_broker_service.run_stress_test(request)
    return _ok("Paper stress scenario completed.", result.model_dump(mode="json"))


@router.get("/reports/summary", response_model=ApiResponse)
def report_summary(container: ServiceContainerDependency) -> ApiResponse:
    return _ok(
        "Paper session summary.",
        container.paper_broker_service.get_summary().model_dump(mode="json"),
    )


@router.post("/reports/export", response_model=ApiResponse)
def export_reports(
    request: PaperExportRequest, container: ServiceContainerDependency
) -> ApiResponse:
    try:
        result = container.paper_broker_service.export_reports(request)
    except (OSError, ValueError) as error:
        return _blocked(ValueError(f"Report export failed: {error}"))
    return _ok("Paper reports exported.", result.model_dump(mode="json"), result.warnings)


@router.get("/real-readiness", response_model=ApiResponse)
def real_readiness(container: ServiceContainerDependency) -> ApiResponse:
    result = container.paper_broker_service.get_real_readiness()
    return _ok(
        "Real-readiness is advisory and cannot unlock real trading.",
        result.model_dump(mode="json"),
        result.reasons,
    )
