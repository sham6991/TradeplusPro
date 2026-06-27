"""Phase 8 Trade Strategy APIs; planning only, never execution."""

from fastapi import APIRouter

from backend.api.dependencies import ServiceContainerDependency
from backend.contracts.trade_strategy import (
    ActiveTradeSnapshot,
    PostTradeReviewRequest,
    TradeStrategySampleRequest,
    TradeThesis,
)
from backend.core.responses import ApiResponse

router = APIRouter(prefix="/api/trade-strategy")


def _ok(message: str, data: object = None) -> ApiResponse:
    return ApiResponse(
        success=True,
        message=f"DECISION ONLY: {message}",
        data=data,
        warnings=[
            "Module 2 does not execute real, paper, or backtest orders.",
            "Every Module 3 instruction is unexecuted and requires fresh safety validation.",
        ],
    )


def _blocked(error: ValueError) -> ApiResponse:
    return ApiResponse(
        success=False,
        error_code="TRADE_STRATEGY_ACTION_BLOCKED",
        message=f"DECISION ONLY: {error}",
    )


@router.get("/status", response_model=ApiResponse)
def status(container: ServiceContainerDependency) -> ApiResponse:
    result = container.trade_strategy_service.get_status()
    return _ok(result.message, result.model_dump(mode="json"))


@router.get("/decision", response_model=ApiResponse)
def decision(container: ServiceContainerDependency) -> ApiResponse:
    result = container.trade_strategy_service.get_latest_decision()
    return _ok("Latest strategy decision.", result.model_dump(mode="json"))


@router.post("/evaluate", response_model=ApiResponse)
def evaluate(container: ServiceContainerDependency) -> ApiResponse:
    try:
        result = container.trade_strategy_service.evaluate_current()
    except ValueError as error:
        return _blocked(error)
    return _ok("Current canonical context evaluated.", result.model_dump(mode="json"))


@router.post("/evaluate-sample", response_model=ApiResponse)
def evaluate_sample(
    request: TradeStrategySampleRequest,
    container: ServiceContainerDependency,
) -> ApiResponse:
    if container.settings.environment not in {"development", "test"}:
        return _blocked(ValueError("Sample evaluation is development/test only."))
    try:
        result = container.trade_strategy_service.evaluate_from_context(request.context)
    except ValueError as error:
        return _blocked(error)
    return _ok("Sample strategy context evaluated.", result.model_dump(mode="json"))


@router.get("/thesis", response_model=ApiResponse)
def thesis(container: ServiceContainerDependency) -> ApiResponse:
    result = container.trade_strategy_service.get_latest_decision().trade_thesis
    data = result.model_dump(mode="json") if isinstance(result, TradeThesis) else result
    return _ok("Latest trade thesis.", data)


@router.get("/entry", response_model=ApiResponse)
def entry(container: ServiceContainerDependency) -> ApiResponse:
    result = container.trade_strategy_service.get_latest_decision()
    return _ok(
        "Latest entry classification.",
        {
            "entry_type": result.entry_type,
            "entry_type_quality": result.entry_type_quality,
            "entry_readiness": result.entry_readiness,
            "entry_urgency": result.entry_urgency,
            "entry_trigger": result.entry_trigger,
            "entry_zone": result.entry_zone.model_dump(mode="json"),
            "reasons": result.entry_type_reason,
            "missing_confirmations": result.missing_confirmations,
        },
    )


@router.get("/mode-suitability", response_model=ApiResponse)
def mode_suitability(container: ServiceContainerDependency) -> ApiResponse:
    result = container.trade_strategy_service.get_latest_decision()
    return _ok(
        "Latest selected-mode suitability.",
        {
            "selected_mode": result.selected_mode,
            "mode_suitability": result.mode_suitability,
            "reason": result.mode_suitability_reason,
        },
    )


@router.get("/trade-quality", response_model=ApiResponse)
def trade_quality(container: ServiceContainerDependency) -> ApiResponse:
    result = container.trade_strategy_service.get_latest_decision()
    return _ok(
        "Latest trade-quality grade.",
        {
            "grade": result.trade_quality_grade,
            "score": result.trade_quality_score,
            "reason": result.grade_reason,
            "real_allowed": result.real_mode_allowed_by_grade,
            "paper_allowed": result.paper_mode_allowed_by_grade,
            "backtest_allowed": result.backtest_mode_allowed_by_grade,
        },
    )


@router.get("/sl-target-plan", response_model=ApiResponse)
def sl_target_plan(container: ServiceContainerDependency) -> ApiResponse:
    result = container.trade_strategy_service.get_latest_decision()
    return _ok(
        "Latest protective SL, target, and reward-risk plans.",
        {
            "initial_sl_plan": _dump(result.initial_sl_plan),
            "breathing_room": result.sl_breathing_room_status.model_dump(mode="json"),
            "target_plan": _dump(result.target_plan),
            "risk_reward_plan": result.risk_reward_plan.model_dump(mode="json"),
        },
    )


@router.get("/time-stop", response_model=ApiResponse)
def time_stop(container: ServiceContainerDependency) -> ApiResponse:
    result = container.trade_strategy_service.get_latest_decision().time_stop_plan
    return _ok("Latest time-stop plan.", result.model_dump(mode="json"))


@router.get("/premium-response", response_model=ApiResponse)
def premium_response(container: ServiceContainerDependency) -> ApiResponse:
    result = container.trade_strategy_service.get_latest_decision().premium_response_expectation
    return _ok("Latest premium-response expectation.", result.model_dump(mode="json"))


@router.get("/exit", response_model=ApiResponse)
def exit_decision(container: ServiceContainerDependency) -> ApiResponse:
    result = container.trade_strategy_service.get_latest_decision()
    management = container.trade_strategy_service.latest_management
    exit_result = management.exit_decision if management else result.exit_decision
    return _ok("Latest exit decision.", exit_result.model_dump(mode="json"))


@router.get("/sl-phase", response_model=ApiResponse)
def sl_phase(container: ServiceContainerDependency) -> ApiResponse:
    management = container.trade_strategy_service.latest_management
    result = (
        management.sl_phase_decision
        if management
        else container.trade_strategy_service.get_latest_decision().adaptive_sl_plan
    )
    return _ok("Latest adaptive SL phase.", result.model_dump(mode="json"))


@router.get("/mfe-mae", response_model=ApiResponse)
def mfe_mae(container: ServiceContainerDependency) -> ApiResponse:
    management = container.trade_strategy_service.latest_management
    data = management.mfe_mae_snapshot.model_dump(mode="json") if management else None
    return _ok("Latest MFE/MAE snapshot.", data)


@router.get("/reentry", response_model=ApiResponse)
def reentry(container: ServiceContainerDependency) -> ApiResponse:
    result = container.trade_strategy_service.get_latest_decision().reentry_plan
    return _ok("Latest re-entry status.", result.model_dump(mode="json"))


@router.get("/risk-state", response_model=ApiResponse)
def risk_state(container: ServiceContainerDependency) -> ApiResponse:
    result = container.trade_strategy_service.get_latest_decision().strategy_risk_state
    return _ok("Latest strategy risk state.", result.model_dump(mode="json"))


@router.post("/manage-active-trade", response_model=ApiResponse)
def manage_active_trade(
    request: ActiveTradeSnapshot,
    container: ServiceContainerDependency,
) -> ApiResponse:
    result = container.trade_strategy_service.manage_active_trade(request)
    return _ok("Active trade managed without execution.", result.model_dump(mode="json"))


@router.post("/post-trade-review", response_model=ApiResponse)
def post_trade_review(
    request: PostTradeReviewRequest,
    container: ServiceContainerDependency,
) -> ApiResponse:
    result = container.trade_strategy_service.generate_post_trade_review(request.trade_result)
    return _ok(
        "Post-trade review generated without account mutation.", result.model_dump(mode="json")
    )


def _dump(value: object) -> object:
    return value.model_dump(mode="json") if hasattr(value, "model_dump") else value
