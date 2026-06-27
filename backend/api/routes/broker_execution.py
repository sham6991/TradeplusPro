"""Phase 9 broker execution APIs: dry-run/fake workflows and locked real actions."""

from fastapi import APIRouter

from backend.api.dependencies import ServiceContainerDependency
from backend.contracts.broker_execution import (
    BrokerCancelRequest,
    BrokerExecutionMode,
    BrokerModifyRequest,
    BrokerOrderRole,
    BrokerWorkflowRequest,
    FakeFillRequest,
    KillSwitchTriggerRequest,
)
from backend.core.responses import ApiResponse

router = APIRouter(prefix="/api/broker-execution")


def _ok(message: str, data: object = None) -> ApiResponse:
    return ApiResponse(
        success=True,
        message=f"PHASE 9 SAFE EXECUTION: {message}",
        data=data,
        warnings=["Real Zerodha order writes remain locked."],
    )


def _result(message: str, result: object) -> ApiResponse:
    data = result.model_dump(mode="json") if hasattr(result, "model_dump") else result
    accepted = bool(getattr(result, "accepted_by_adapter", False))
    return ApiResponse(
        success=accepted,
        error_code=None if accepted else getattr(result, "broker_status", None),
        message=message,
        data=data,
        warnings=["A broker order ID is acknowledgement, not proof of fill."],
    )


def _workflow(
    request: BrokerWorkflowRequest,
    container: ServiceContainerDependency,
    role: BrokerOrderRole,
    mode: BrokerExecutionMode,
) -> ApiResponse:
    safe_request = request.model_copy(update={"order_role": role, "execution_mode": mode})
    try:
        result = container.broker_execution_service.execute_workflow(safe_request)
    except (KeyError, ValueError) as error:
        return ApiResponse(
            success=False,
            error_code="BROKER_EXECUTION_ACTION_BLOCKED",
            message=str(error),
        )
    return _result(result.status_message, result)


@router.get("/status", response_model=ApiResponse)
def status(container: ServiceContainerDependency) -> ApiResponse:
    result = container.broker_execution_service.get_status()
    return _ok(result.message, result.model_dump(mode="json"))


@router.get("/mode", response_model=ApiResponse)
def mode(container: ServiceContainerDependency) -> ApiResponse:
    return _ok(
        "Broker execution mode and safety locks.", container.broker_execution_service.get_mode()
    )


@router.post("/dry-run/entry", response_model=ApiResponse)
def dry_run_entry(
    request: BrokerWorkflowRequest, container: ServiceContainerDependency
) -> ApiResponse:
    return _workflow(request, container, BrokerOrderRole.ENTRY, BrokerExecutionMode.DRY_RUN)


@router.post("/dry-run/protective-sl", response_model=ApiResponse)
def dry_run_protective_sl(
    request: BrokerWorkflowRequest, container: ServiceContainerDependency
) -> ApiResponse:
    return _workflow(
        request,
        container,
        BrokerOrderRole.PROTECTIVE_SL,
        BrokerExecutionMode.DRY_RUN,
    )


@router.post("/dry-run/exit", response_model=ApiResponse)
def dry_run_exit(
    request: BrokerWorkflowRequest, container: ServiceContainerDependency
) -> ApiResponse:
    return _workflow(
        request,
        container,
        BrokerOrderRole.STRATEGY_EXIT,
        BrokerExecutionMode.DRY_RUN,
    )


@router.post("/fake/entry", response_model=ApiResponse)
def fake_entry(
    request: BrokerWorkflowRequest, container: ServiceContainerDependency
) -> ApiResponse:
    return _workflow(request, container, BrokerOrderRole.ENTRY, BrokerExecutionMode.FAKE_BROKER)


@router.post("/fake/protective-sl", response_model=ApiResponse)
def fake_protective_sl(
    request: BrokerWorkflowRequest, container: ServiceContainerDependency
) -> ApiResponse:
    return _workflow(
        request,
        container,
        BrokerOrderRole.PROTECTIVE_SL,
        BrokerExecutionMode.FAKE_BROKER,
    )


@router.post("/fake/exit", response_model=ApiResponse)
def fake_exit(request: BrokerWorkflowRequest, container: ServiceContainerDependency) -> ApiResponse:
    return _workflow(
        request,
        container,
        BrokerOrderRole.STRATEGY_EXIT,
        BrokerExecutionMode.FAKE_BROKER,
    )


@router.post("/fake/fill", response_model=ApiResponse)
def fake_fill(request: FakeFillRequest, container: ServiceContainerDependency) -> ApiResponse:
    try:
        result = container.broker_execution_service.apply_fake_fill(request)
    except (KeyError, ValueError) as error:
        return ApiResponse(
            success=False,
            error_code="FAKE_FILL_BLOCKED",
            message=str(error),
        )
    return _ok("Fake broker fill applied.", result.model_dump(mode="json"))


@router.post("/real/entry", response_model=ApiResponse)
def real_entry(
    request: BrokerWorkflowRequest, container: ServiceContainerDependency
) -> ApiResponse:
    result = container.broker_execution_service.real_locked_place(
        request.model_copy(update={"order_role": BrokerOrderRole.ENTRY})
    )
    return _result(result.status_message, result)


@router.post("/real/modify", response_model=ApiResponse)
def real_modify(request: BrokerModifyRequest, container: ServiceContainerDependency) -> ApiResponse:
    result = container.broker_execution_service.modify(
        request.model_copy(update={"execution_mode": BrokerExecutionMode.REAL_LOCKED})
    )
    return _result(result.status_message, result)


@router.post("/real/cancel", response_model=ApiResponse)
def real_cancel(request: BrokerCancelRequest, container: ServiceContainerDependency) -> ApiResponse:
    result = container.broker_execution_service.cancel(
        request.model_copy(update={"execution_mode": BrokerExecutionMode.REAL_LOCKED})
    )
    return _result(result.status_message, result)


@router.get("/orders", response_model=ApiResponse)
def orders(container: ServiceContainerDependency) -> ApiResponse:
    return _ok(
        "Stored local broker-order views.",
        [item.model_dump(mode="json") for item in container.broker_execution_service.list_orders()],
    )


@router.get("/trades", response_model=ApiResponse)
def trades(container: ServiceContainerDependency) -> ApiResponse:
    return _ok(
        "Stored trade-protection state.",
        [item.model_dump(mode="json") for item in container.broker_execution_service.list_trades()],
    )


@router.get("/events", response_model=ApiResponse)
def events(container: ServiceContainerDependency) -> ApiResponse:
    return _ok(
        "Execution events.",
        [item.model_dump(mode="json") for item in container.broker_execution_service.list_events()],
    )


@router.get("/checklist/latest", response_model=ApiResponse)
def latest_checklist(container: ServiceContainerDependency) -> ApiResponse:
    result = container.broker_execution_service.latest_checklist
    return _ok(
        "Latest pre-order safety checklist.",
        result.model_dump(mode="json") if result else None,
    )


@router.post("/reconcile", response_model=ApiResponse)
def reconcile(container: ServiceContainerDependency) -> ApiResponse:
    result = container.broker_execution_service.reconcile()
    return _ok("Local and fake-broker state reconciled.", result.model_dump(mode="json"))


@router.get("/reconciliation/latest", response_model=ApiResponse)
def latest_reconciliation(container: ServiceContainerDependency) -> ApiResponse:
    result = container.broker_execution_service.latest_reconciliation
    return _ok("Latest reconciliation report.", result.model_dump(mode="json"))


@router.post("/crash-recovery/run", response_model=ApiResponse)
def crash_recovery(container: ServiceContainerDependency) -> ApiResponse:
    result = container.broker_execution_service.run_crash_recovery()
    return _ok("Crash-recovery inspection completed.", result.model_dump(mode="json"))


@router.get("/manual-intervention/status", response_model=ApiResponse)
def manual_intervention(container: ServiceContainerDependency) -> ApiResponse:
    return _ok(
        "Manual intervention detection state.",
        container.broker_execution_service.manual_intervention_status(),
    )


@router.post("/kill-switch/trigger", response_model=ApiResponse)
def trigger_kill_switch(
    request: KillSwitchTriggerRequest, container: ServiceContainerDependency
) -> ApiResponse:
    result = container.broker_execution_service.trigger_kill_switch(request.reason)
    return _ok("Kill switch triggered.", result.model_dump(mode="json"))


@router.post("/kill-switch/reset", response_model=ApiResponse)
def reset_kill_switch(container: ServiceContainerDependency) -> ApiResponse:
    try:
        result = container.broker_execution_service.reset_kill_switch()
    except ValueError as error:
        return ApiResponse(
            success=False,
            error_code="KILL_SWITCH_RESET_BLOCKED",
            message=str(error),
        )
    return _ok("Kill switch reset after safe-state validation.", result.model_dump(mode="json"))


@router.get("/kill-switch/status", response_model=ApiResponse)
def kill_switch_status(container: ServiceContainerDependency) -> ApiResponse:
    result = container.broker_execution_service.kill_switch.state
    return _ok("Kill switch state.", result.model_dump(mode="json"))
