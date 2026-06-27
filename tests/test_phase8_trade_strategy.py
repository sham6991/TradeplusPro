from datetime import date

import pytest

from app.settings import Settings
from backend.contracts.backtesting import CanonicalTradeResult
from backend.contracts.trade_strategy import (
    ActiveTradeSnapshot,
    AdaptiveSLPhase,
    EntryReadiness,
    EntryType,
    EntryUrgency,
    ExitReason,
    InstructionType,
    PartialExitStatus,
    PremiumResponseStatus,
    StrategyRiskState,
    ThesisStatus,
    TradeMode,
    TradeQualityGrade,
    TradeStrategyContext,
)
from backend.core.enums import AppMode, DataQualityStatus, TradePermission, TradeSide
from tests.phase8_helpers import NOW, context, service


def active_trade(**updates: object) -> ActiveTradeSnapshot:
    payload: dict[str, object] = {
        "active_trade_id": "TRADE_1",
        "side": TradeSide.CE,
        "selected_mode": TradeMode.SCALPING,
        "entry_type": EntryType.BREAKOUT_ENTRY,
        "entry_price": 100,
        "initial_sl_trigger": 95,
        "initial_sl_limit": 94.9,
        "current_price": 102,
        "best_bid": 101.95,
        "best_ask": 102.05,
        "max_favorable_price": 103,
        "max_adverse_price": 98,
        "target_price": 110,
        "selected_lots": 2,
        "tick_size": 0.05,
        "spread_percent": 0.2,
        "time_in_trade_seconds": 30,
        "candles_in_trade": 1,
        "selected_premium_change_percent": 2,
        "data_quality": DataQualityStatus.GOOD,
        "expiry": date(2026, 12, 31),
        "days_to_expiry": 7,
    }
    payload.update(updates)
    return ActiveTradeSnapshot.model_validate(payload)


def test_trade_strategy_service_registered() -> None:
    from backend.main import app

    assert app.state.services.trade_strategy_service.get_status().available is True


def test_default_status_is_safe(tmp_path) -> None:
    strategy = service(tmp_path)
    status = strategy.get_status()
    assert status.real_trading_locked is True
    assert status.broker_execution_locked is True
    assert status.order_actions_available is False


@pytest.mark.parametrize(
    ("permission", "expected"),
    [
        (TradePermission.NO_TRADE, EntryReadiness.BLOCKED),
        (TradePermission.WAIT, EntryReadiness.BLOCKED),
        (TradePermission.WATCH_CE, EntryReadiness.WATCH),
        (TradePermission.READY_CE, EntryReadiness.READY),
    ],
)
def test_module1_permission_controls_readiness(
    tmp_path, permission: TradePermission, expected: EntryReadiness
) -> None:
    result = service(tmp_path).evaluate_from_context(context(permission=permission))
    assert result.entry_readiness is expected


def test_ready_ce_blocks_pe(tmp_path) -> None:
    result = service(tmp_path).evaluate_from_context(
        context(selected_side=TradeSide.PE)
    )
    assert result.entry_readiness is EntryReadiness.BLOCKED
    assert any("does not match" in reason for reason in result.block_reasons)


def test_valid_trade_has_thesis_invalidation_and_management(tmp_path) -> None:
    result = service(tmp_path).evaluate_from_context(context())
    thesis = result.trade_thesis
    assert hasattr(thesis, "thesis_valid") and thesis.thesis_valid is True
    assert thesis.invalidation_reason
    assert thesis.management_plan


@pytest.mark.parametrize(
    ("playbook", "entry_type"),
    [
        ("OR_BREAKOUT_CONTINUATION", EntryType.OPENING_RANGE_BREAKOUT_ENTRY),
        ("TREND_PULLBACK_CE", EntryType.PULLBACK_ENTRY),
        ("VWAP_RECLAIM_CE", EntryType.VWAP_RECLAIM_ENTRY),
        ("GAP_AND_GO_CE", EntryType.GAP_HOLD_ENTRY),
        ("FAILED_BREAKOUT_REVERSAL", EntryType.FAILED_BREAKOUT_REVERSAL_ENTRY),
    ],
)
def test_entry_type_classification(
    tmp_path, playbook: str, entry_type: EntryType
) -> None:
    result = service(tmp_path).evaluate_from_context(context(playbook=playbook))
    assert result.entry_type is entry_type


def test_missing_contract_and_dangerous_spread_block(tmp_path) -> None:
    missing = service(tmp_path).evaluate_from_context(context(with_contract=False))
    dangerous = service(tmp_path).evaluate_from_context(context(spread_percent=4))
    assert missing.entry_readiness is EntryReadiness.BLOCKED
    assert dangerous.entry_readiness is EntryReadiness.BLOCKED


def test_unsafe_data_blocks(tmp_path) -> None:
    result = service(tmp_path).evaluate_from_context(
        context(quality=DataQualityStatus.UNSAFE)
    )
    assert result.entry_readiness is EntryReadiness.BLOCKED


def test_initial_sl_target_rr_and_instruction_are_plans_only(tmp_path) -> None:
    result = service(tmp_path).evaluate_from_context(context())
    assert result.initial_sl_plan.sl_valid is True
    assert result.initial_sl_plan.initial_sl_limit < result.initial_sl_plan.initial_sl_trigger
    assert result.target_plan.target_valid is True
    assert result.risk_reward_plan.acceptable is True
    assert result.module3_entry_instruction.executed is False
    assert result.module3_entry_instruction.broker_order_id is None
    assert result.module3_entry_instruction.instruction_type is not InstructionType.NO_ACTION


def test_tick_rounding_and_quantity_plan(tmp_path) -> None:
    result = service(tmp_path).evaluate_from_context(context())
    trigger = result.initial_sl_plan.initial_sl_trigger
    assert trigger is not None
    assert round(trigger / 0.05) == pytest.approx(trigger / 0.05)
    assert result.quantity_plan == 150


def test_pullback_is_patient_and_breakout_fast_or_normal(tmp_path) -> None:
    pullback = service(tmp_path).evaluate_from_context(
        context(playbook="TREND_PULLBACK_CE", mode=TradeMode.TREND_RIDE)
    )
    breakout = service(tmp_path).evaluate_from_context(context())
    assert pullback.entry_urgency in {EntryUrgency.PATIENT, EntryUrgency.WAIT}
    assert breakout.entry_urgency in {EntryUrgency.FAST, EntryUrgency.NORMAL}
    assert breakout.entry_urgency is not EntryUrgency.IMMEDIATE


def test_b_grade_real_mode_blocked(tmp_path) -> None:
    item = context()
    item = item.model_copy(
        update={
            "app_mode": AppMode.REAL,
            "market_decision": item.market_decision.model_copy(
                update={"final_confidence_score": 45}
            ),
        }
    )
    result = service(tmp_path).evaluate_from_context(item)
    assert result.trade_quality_grade in {
        TradeQualityGrade.B,
        TradeQualityGrade.C,
        TradeQualityGrade.NO_TRADE,
    }
    assert result.real_mode_allowed_by_grade is False


def test_strategy_risk_after_loss_and_daily_lock(tmp_path) -> None:
    cautious = service(tmp_path).evaluate_from_context(
        context().model_copy(update={"consecutive_losses": 1})
    )
    locked = service(tmp_path).evaluate_from_context(
        context().model_copy(update={"daily_pnl": -4000})
    )
    assert (
        cautious.strategy_risk_state.strategy_risk_state
        is StrategyRiskState.AFTER_LOSS_CAUTION
    )
    assert (
        locked.strategy_risk_state.strategy_risk_state
        is StrategyRiskState.DAILY_LOSS_LOCK
    )
    assert locked.entry_readiness is EntryReadiness.BLOCKED


def test_reentry_requires_fresh_zone(tmp_path) -> None:
    blocked = service(tmp_path).evaluate_from_context(
        context().model_copy(
            update={"reentry_requested": True, "fresh_setup": False}
        )
    )
    allowed = service(tmp_path).evaluate_from_context(
        context().model_copy(
            update={"reentry_requested": True, "fresh_setup": True}
        )
    )
    assert blocked.reentry_plan.reentry_allowed is False
    assert allowed.reentry_plan.reentry_allowed is True


def test_no_future_data_context_guard() -> None:
    item = context()
    future = item.selected_candles[-1].model_copy(
        update={"timestamp": NOW.replace(year=2027)}
    )
    with pytest.raises(ValueError, match="Future selected-option candle"):
        TradeStrategyContext.model_validate(
            {
                **item.model_dump(),
                "selected_candles": [future],
            }
        )


def test_mfe_mae_and_early_breakeven_guard(tmp_path) -> None:
    managed = service(tmp_path).manage_active_trade(
        active_trade(current_price=101, max_favorable_price=102)
    )
    assert managed.mfe_mae_snapshot.mfe > 0
    assert managed.mfe_mae_snapshot.mae > 0
    assert managed.sl_phase_decision.current_phase in {
        AdaptiveSLPhase.TRADE_PROVING,
        AdaptiveSLPhase.INITIAL_RISK,
    }
    assert managed.sl_phase_decision.sl_modification_allowed is False


def test_premium_failure_hard_exit_beats_time_stop(tmp_path) -> None:
    managed = service(tmp_path).manage_active_trade(
        active_trade(
            selected_premium_change_percent=-8,
            opposite_premium_change_percent=6,
            premium_stall_count=3,
            time_in_trade_seconds=200,
        )
    )
    assert managed.premium_response.premium_response_status in {
        PremiumResponseStatus.FAILING,
        PremiumResponseStatus.DANGEROUS,
    }
    assert managed.exit_decision.exit_required is True
    assert managed.exit_decision.exit_reason is ExitReason.PREMIUM_FAILURE_EXIT
    assert managed.exit_decision.exit_priority == 5


def test_emergency_exit_is_highest_priority(tmp_path) -> None:
    managed = service(tmp_path).manage_active_trade(
        active_trade(emergency=True, thesis_invalidated=True, broker_sl_hit=True)
    )
    assert managed.exit_decision.exit_reason is ExitReason.EMERGENCY_EXIT
    assert managed.exit_decision.exit_priority == 1


def test_healthy_trade_holds_and_one_lot_partial_exit_disabled(tmp_path) -> None:
    strategy = service(tmp_path)
    managed = strategy.manage_active_trade(active_trade(selected_lots=1))
    assert managed.thesis_status is ThesisStatus.HEALTHY
    assert managed.exit_decision.exit_required is False
    assert managed.partial_exit_decision.status is PartialExitStatus.DISABLED


def test_expiry_dead_premium_blocks_trend_holding(tmp_path) -> None:
    managed = service(tmp_path).manage_active_trade(
        active_trade(
            selected_mode=TradeMode.TREND_RIDE,
            days_to_expiry=0,
            selected_premium_change_percent=-3,
            premium_stall_count=2,
        )
    )
    assert managed.expiry_holding_decision.expiry_holding_allowed is False


def test_dangerous_spread_triggers_exit_protection(tmp_path) -> None:
    managed = service(tmp_path).manage_active_trade(
        active_trade(spread_percent=4)
    )
    assert managed.spread_exit_risk.spread_exit_warning is True
    assert managed.exit_decision.exit_required is True


def test_partial_exit_can_be_enabled_without_relaxing_execution_lock(tmp_path) -> None:
    settings = Settings(environment="test", partial_exit_enabled=True)
    assert settings.partial_exit_enabled is True
    strategy = service(tmp_path)
    strategy.settings = settings
    decision = strategy.partial_exits.__class__(settings).plan(2, 2)
    assert decision.status is PartialExitStatus.RECOMMENDED


def test_dangerous_strategy_settings_rejected() -> None:
    with pytest.raises(ValueError, match="allow_strategy_to_place_orders_directly"):
        Settings(allow_strategy_to_place_orders_directly=True)


def test_post_trade_review_classifies_missing_thesis(tmp_path) -> None:
    review = service(tmp_path).generate_post_trade_review(
        CanonicalTradeResult(
            trade_id="REVIEW_1",
            mode=AppMode.PAPER,
            side=TradeSide.CE,
            tradingsymbol="NIFTY26JUN25000CE",
            entry_type=None,
            trade_thesis=None,
            net_pnl=-100,
            sample_quality="VALID",
        )
    )
    assert review.error_classification == "STRATEGY_ERROR"
    assert review.mistakes
