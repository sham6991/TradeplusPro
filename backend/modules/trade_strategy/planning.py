"""Protective SL, target, risk-reward, time-stop, and instruction planning."""

from __future__ import annotations

import math

from app.settings import Settings
from backend.contracts.trade_strategy import (
    EntryReadiness,
    EntryType,
    EntryUrgency,
    InitialSLPlan,
    InstructionType,
    Module3Instruction,
    PartialExitDecision,
    PartialExitStatus,
    ReEntryDecision,
    ReEntryStatus,
    RiskRewardPlan,
    SLBreathingRoomDecision,
    SLStrategy,
    TargetPlan,
    TargetStrategy,
    TimeStopAction,
    TimeStopPlan,
    TradeMode,
    TradeStrategyContext,
)


def _floor_tick(value: float, tick_size: float) -> float:
    return round(math.floor((value + 1e-9) / tick_size) * tick_size, 10)


def _ceil_tick(value: float, tick_size: float) -> float:
    return round(math.ceil((value - 1e-9) / tick_size) * tick_size, 10)


class SLBreathingRoomEngine:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def evaluate(
        self, context: TradeStrategyContext, entry_type: EntryType
    ) -> SLBreathingRoomDecision:
        tick = context.selected_tick
        instrument = context.selected_contract
        if (
            tick is None
            or tick.last_price is None
            or instrument is None
            or instrument.tick_size is None
        ):
            return SLBreathingRoomDecision(
                breathing_room_status="UNAVAILABLE",
                reason=["Premium or tick-size metadata is unavailable."],
            )
        base_ticks = self.settings.minimum_sl_distance_ticks
        if context.selected_mode is TradeMode.TREND_RIDE:
            base_ticks += 4
        if entry_type in {EntryType.PULLBACK_ENTRY, EntryType.RETEST_ENTRY}:
            base_ticks += 3
        if tick.spread is not None:
            base_ticks = max(base_ticks, int(math.ceil(tick.spread / instrument.tick_size)) + 2)
        distance = base_ticks * instrument.tick_size
        return SLBreathingRoomDecision(
            breathing_room_status="ADEQUATE",
            minimum_sl_distance=self.settings.minimum_sl_distance_ticks * instrument.tick_size,
            recommended_sl_distance=distance,
            final_sl_distance=distance,
            reason=[f"{base_ticks} ticks reserved for spread, noise, entry type, and mode."],
        )


class InitialSLPlanner:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.breathing = SLBreathingRoomEngine(settings)

    def build(
        self, context: TradeStrategyContext, entry_type: EntryType
    ) -> tuple[InitialSLPlan, SLBreathingRoomDecision]:
        tick = context.selected_tick
        instrument = context.selected_contract
        breathing = self.breathing.evaluate(context, entry_type)
        if (
            tick is None
            or tick.last_price is None
            or instrument is None
            or instrument.tick_size is None
            or instrument.lot_size is None
            or breathing.final_sl_distance is None
        ):
            return InitialSLPlan(), breathing
        entry = tick.best_ask or tick.last_price
        structure_low = min(
            (candle.low for candle in context.selected_candles[-3:]),
            default=entry - breathing.final_sl_distance,
        )
        raw_trigger = min(
            entry - breathing.final_sl_distance,
            structure_low - instrument.tick_size,
        )
        trigger = _floor_tick(raw_trigger, instrument.tick_size)
        limit_price = _floor_tick(
            trigger - self.settings.sl_limit_buffer_ticks * instrument.tick_size,
            instrument.tick_size,
        )
        distance = entry - trigger
        valid = trigger > 0 and limit_price > 0 and limit_price < trigger < entry
        quantity = instrument.lot_size * context.selected_lots
        risk_per_lot = distance * instrument.lot_size
        return (
            InitialSLPlan(
                sl_strategy=(
                    SLStrategy.HYBRID_STRUCTURE_ATR_SL if valid else SLStrategy.INVALID_SL
                ),
                sl_basis="Selected-option recent structure plus mode/spread breathing room.",
                entry_reference_price=entry,
                initial_sl_trigger=trigger if valid else None,
                initial_sl_limit=limit_price if valid else None,
                sl_buffer=trigger - limit_price if valid else None,
                sl_distance_points=distance if valid else None,
                sl_distance_percent=(distance / entry * 100) if valid else None,
                sl_distance_ticks=(int(round(distance / instrument.tick_size)) if valid else None),
                risk_per_lot=risk_per_lot if valid else None,
                total_risk_estimate=distance * quantity if valid else None,
                breathing_room_required=True,
                breathing_room_reason=breathing.reason,
                invalidation_level=trigger if valid else None,
                tick_rounded=True,
                sl_valid=valid,
                sl_invalid_reason=None if valid else "SL trigger/limit relationship is invalid.",
                module3_protective_sl_instruction=(
                    InstructionType.PLACE_PROTECTIVE_SL_AFTER_FILL.value
                    if valid
                    else InstructionType.NO_ACTION.value
                ),
            ),
            breathing,
        )


class TargetPlanner:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def build(
        self, context: TradeStrategyContext, sl: InitialSLPlan
    ) -> tuple[TargetPlan, RiskRewardPlan]:
        instrument = context.selected_contract
        if (
            not sl.sl_valid
            or sl.entry_reference_price is None
            or sl.initial_sl_trigger is None
            or instrument is None
            or instrument.tick_size is None
            or instrument.lot_size is None
        ):
            return TargetPlan(), RiskRewardPlan(
                selected_lots=context.selected_lots,
                reason=["Target cannot be planned without a valid SL."],
            )
        minimum_rr = (
            self.settings.minimum_reward_risk_scalping
            if context.selected_mode is TradeMode.SCALPING
            else self.settings.minimum_reward_risk_trend_ride
        )
        risk = sl.entry_reference_price - sl.initial_sl_trigger
        target = _ceil_tick(
            sl.entry_reference_price + risk * minimum_rr,
            instrument.tick_size,
        )
        secondary = _ceil_tick(sl.entry_reference_price + risk * 2, instrument.tick_size)
        stretch = _ceil_tick(sl.entry_reference_price + risk * 3, instrument.tick_size)
        reward = target - sl.entry_reference_price
        rr = reward / risk if risk > 0 else 0
        quantity = instrument.lot_size * context.selected_lots
        estimated_cost_drag = (
            (context.selected_tick.spread or 0) * quantity if context.selected_tick else 0
        )
        acceptable = rr >= minimum_rr and reward * quantity > estimated_cost_drag
        strategy = (
            TargetStrategy.SCALP_QUICK_TARGET
            if context.selected_mode is TradeMode.SCALPING
            else TargetStrategy.TREND_RIDE_TRAIL
        )
        target_plan = TargetPlan(
            target_strategy=strategy if acceptable else TargetStrategy.NO_VALID_TARGET,
            primary_target=target if acceptable else None,
            secondary_target=secondary if acceptable else None,
            stretch_target=stretch if acceptable else None,
            target_basis=f"{minimum_rr:.2f}R minimum with spread-cost awareness.",
            expected_R=round(rr, 2),
            minimum_reward_risk=minimum_rr,
            target_valid=acceptable,
            target_invalid_reason=None
            if acceptable
            else "Expected reward does not justify risk/cost.",
            target_extension_allowed=(acceptable and self.settings.target_extension_enabled),
            target_extension_conditions=[
                "Premium response remains strong.",
                "Market structure remains aligned.",
                "Spread and time risk remain acceptable.",
            ],
            target_reduction_conditions=[
                "Premium stalls or opposite premium strengthens.",
                "Expiry, event, or spread risk increases.",
            ],
            module3_target_exit_instruction=(
                InstructionType.EXIT_USING_CONTROLLED_SELL_LIMIT.value
                if acceptable
                else InstructionType.NO_ACTION.value
            ),
        )
        rr_plan = RiskRewardPlan(
            estimated_entry=sl.entry_reference_price,
            estimated_sl=sl.initial_sl_trigger,
            estimated_target=target if acceptable else None,
            risk_points=round(risk, 4),
            reward_points=round(reward, 4),
            reward_risk_ratio=round(rr, 2),
            risk_per_lot=round(risk * instrument.lot_size, 2),
            estimated_total_risk=round(risk * quantity, 2),
            selected_lots=context.selected_lots,
            quantity=quantity,
            grade_impact=5 if acceptable else -30,
            acceptable=acceptable,
            reason=[
                f"Reward-risk is {rr:.2f}R; required minimum is {minimum_rr:.2f}R.",
                f"Estimated spread drag is {estimated_cost_drag:.2f}.",
            ],
        )
        return target_plan, rr_plan


class TimeStopEngine:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def plan(self, mode: TradeMode) -> TimeStopPlan:
        if mode is TradeMode.SCALPING:
            return TimeStopPlan(
                deadline_seconds=self.settings.scalping_time_stop_seconds_max,
                hard_exit_after=self.settings.scalping_time_stop_seconds_max,
                action_if_no_progress=TimeStopAction.TIGHTEN_SL,
                extension_allowed=self.settings.allow_time_stop_extension_once,
                reason=["Scalp must show favorable premium movement within 60-120 seconds."],
            )
        return TimeStopPlan(
            deadline_candles=self.settings.trend_ride_time_stop_candles_max,
            hard_exit_after=self.settings.trend_ride_time_stop_candles_max,
            action_if_no_progress=TimeStopAction.REASSESS,
            extension_allowed=self.settings.allow_time_stop_extension_once,
            reason=["Trend Ride must show structure progress within 2-4 closed candles."],
        )


class Module3InstructionPlanner:
    def entry(
        self,
        context: TradeStrategyContext,
        readiness: EntryReadiness,
        urgency: EntryUrgency,
        sl: InitialSLPlan,
        target: TargetPlan,
        reasons: list[str],
    ) -> Module3Instruction:
        if readiness is not EntryReadiness.READY or not sl.sl_valid or not target.target_valid:
            return Module3Instruction(reason_summary=reasons or ["No validated entry action."])
        instruction_type = (
            InstructionType.PLACE_CONTROLLED_LIMIT_ENTRY_WITH_SHORT_TIMEOUT
            if urgency is EntryUrgency.FAST
            else InstructionType.PLACE_PATIENT_LIMIT_ENTRY
            if urgency is EntryUrgency.PATIENT
            else InstructionType.PLACE_CONTROLLED_LIMIT_ENTRY
        )
        return Module3Instruction(
            instruction_type=instruction_type,
            side=context.selected_side,
            order_role="ENTRY",
            intended_action="Future Module 3 may validate a controlled LIMIT entry.",
            urgency=urgency,
            timeout_seconds=30 if urgency is EntryUrgency.FAST else 90,
            max_entry_modifications=2,
            max_exit_modifications=2,
            entry_limit_price_plan=(
                context.selected_tick.best_ask
                if context.selected_tick and context.selected_tick.best_ask
                else context.selected_tick.last_price
                if context.selected_tick
                else None
            ),
            protective_sl_plan=sl.model_dump(mode="json"),
            target_exit_plan=target.model_dump(mode="json"),
            allowed_slippage=0,
            reason_summary=reasons,
        )


class PartialExitDecisionEngine:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def plan(self, lots: int, current_r: float = 0) -> PartialExitDecision:
        if not self.settings.partial_exit_enabled:
            return PartialExitDecision(
                status=PartialExitStatus.DISABLED,
                reason=["Partial exit is disabled by default."],
            )
        if lots < self.settings.minimum_lots_for_partial_exit:
            return PartialExitDecision(
                status=PartialExitStatus.NOT_ELIGIBLE,
                reason=["At least two lots are required for a partial exit."],
            )
        if current_r >= self.settings.partial_exit_after_R:
            lots_to_exit = max(1, int(lots * self.settings.partial_exit_fraction))
            return PartialExitDecision(
                status=PartialExitStatus.RECOMMENDED,
                recommended_fraction=self.settings.partial_exit_fraction,
                lots_to_exit=lots_to_exit,
                reason=["Sufficient MFE permits optional risk reduction."],
            )
        return PartialExitDecision(
            status=PartialExitStatus.ELIGIBLE,
            reason=["Lots qualify, but the profit threshold is not reached."],
        )


class ReEntryEngine:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def evaluate(self, context: TradeStrategyContext) -> ReEntryDecision:
        if not self.settings.reentry_enabled:
            return ReEntryDecision(
                reentry_status=ReEntryStatus.DISABLED,
                reason=["Re-entry is disabled."],
            )
        if not context.reentry_requested:
            return ReEntryDecision()
        if context.active_trade_exists or context.pending_entry_exists:
            return ReEntryDecision(
                reentry_status=ReEntryStatus.BLOCKED,
                reason=["Active trade or pending order blocks re-entry."],
            )
        if context.cooldown_remaining_minutes > 0:
            return ReEntryDecision(
                reentry_status=ReEntryStatus.BLOCKED,
                cooldown_remaining=context.cooldown_remaining_minutes,
                reason=["Cooldown has not completed."],
            )
        if not context.fresh_setup:
            return ReEntryDecision(
                reentry_status=ReEntryStatus.BLOCKED,
                required_confirmation=["Fresh zone and new thesis confirmation."],
                reason=["The failed/used setup has not refreshed."],
            )
        return ReEntryDecision(
            reentry_status=ReEntryStatus.ALLOWED_WITH_FRESH_SETUP,
            reentry_allowed=True,
            required_confirmation=["Module 1 READY and full thesis revalidation."],
            reason=["Fresh setup may be evaluated through all normal gates."],
        )
