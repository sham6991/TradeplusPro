"""Active-trade premium, time, risk, adaptive-SL, and exit management."""

from __future__ import annotations

from app.settings import Settings
from backend.contracts.trade_strategy import (
    ActiveTradeSnapshot,
    AdaptiveSLDecision,
    AdaptiveSLPhase,
    ExitDecision,
    ExitReason,
    ExitUrgency,
    ExpiryHoldingDecision,
    InstructionType,
    MfeMaeSnapshot,
    Module3Instruction,
    OppositePremiumStrength,
    PremiumRecommendedAction,
    PremiumResponse,
    PremiumResponseStatus,
    SpreadExitRisk,
    SpreadRiskDecision,
    ThesisStatus,
    TimeStopAction,
    TimeStopPlan,
    TimeStopStatus,
    TradeManagementDecision,
    TradeMode,
    TradeWarningState,
)
from backend.core.enums import DataQualityStatus
from backend.modules.trade_strategy.planning import PartialExitDecisionEngine


class MfeMaeTracker:
    @staticmethod
    def update(snapshot: ActiveTradeSnapshot) -> MfeMaeSnapshot:
        exit_reference = snapshot.best_bid or snapshot.current_price
        favorable = max(snapshot.max_favorable_price or exit_reference, exit_reference)
        adverse = min(snapshot.max_adverse_price or exit_reference, exit_reference)
        risk = snapshot.entry_price - snapshot.initial_sl_trigger
        mfe = max(0, favorable - snapshot.entry_price)
        mae = max(0, snapshot.entry_price - adverse)
        current = exit_reference - snapshot.entry_price
        current_r = current / risk if risk > 0 else 0
        best_r = mfe / risk if risk > 0 else 0
        worst_r = mae / risk if risk > 0 else 0
        return MfeMaeSnapshot(
            entry_price=snapshot.entry_price,
            current_price=exit_reference,
            max_favorable_price=favorable,
            max_adverse_price=adverse,
            mfe=round(mfe, 4),
            mae=round(mae, 4),
            mfe_R=round(best_r, 3),
            mae_R=round(worst_r, 3),
            current_R=round(current_r, 3),
            best_R=round(best_r, 3),
            worst_R=round(-worst_r, 3),
            profit_given_back=round(max(0, favorable - exit_reference), 4),
            favorable_progress_status=(
                "STRONG" if best_r >= 1.5 else "PROVING" if best_r >= 0.5 else "LIMITED"
            ),
            adverse_pressure_status=(
                "HIGH" if worst_r >= 0.8 else "MODERATE" if worst_r >= 0.4 else "LOW"
            ),
        )


class OppositePremiumStrengthEngine:
    @staticmethod
    def evaluate(snapshot: ActiveTradeSnapshot) -> OppositePremiumStrength:
        opposite = snapshot.opposite_premium_change_percent
        selected = snapshot.selected_premium_change_percent
        if opposite is None:
            return OppositePremiumStrength(
                reason=["Opposite premium data is unavailable; confidence is reduced."]
            )
        outperformance = opposite - selected
        score = max(0, min(100, 50 + outperformance * 10))
        warning = (
            TradeWarningState.HARD_EXIT
            if outperformance >= 5
            else TradeWarningState.SOFT_WARNING
            if outperformance >= 2
            else TradeWarningState.NONE
        )
        return OppositePremiumStrength(
            opposite_premium_available=True,
            opposite_premium_strength_score=score,
            opposite_premium_status=(
                "STRONG"
                if warning is TradeWarningState.HARD_EXIT
                else "RISING"
                if warning is TradeWarningState.SOFT_WARNING
                else "NORMAL"
            ),
            selected_vs_opposite_ratio=(selected / opposite if opposite else None),
            warning_level=warning,
            reason=[f"Opposite premium outperformance is {outperformance:.2f} percentage points."],
        )


class ActivePremiumResponseEngine:
    @staticmethod
    def evaluate(
        snapshot: ActiveTradeSnapshot,
        opposite: OppositePremiumStrength,
    ) -> PremiumResponse:
        score = 60 + snapshot.selected_premium_change_percent * 8
        reasons: list[str] = []
        if snapshot.premium_stall_count > 0:
            score -= snapshot.premium_stall_count * 15
            reasons.append(f"Premium stalled for {snapshot.premium_stall_count} checks.")
        if not snapshot.futures_aligned:
            score -= 20
            reasons.append("Futures no longer confirms the selected premium.")
        if snapshot.spread_percent is not None and snapshot.spread_percent >= 3:
            score -= 35
            reasons.append("Premium spread is dangerous.")
        if opposite.warning_level is TradeWarningState.SOFT_WARNING:
            score -= 15
            reasons.extend(opposite.reason)
        elif opposite.warning_level is TradeWarningState.HARD_EXIT:
            score -= 35
            reasons.extend(opposite.reason)
        score = max(0, min(100, score))
        if score >= 80:
            status, action = PremiumResponseStatus.STRONG, PremiumRecommendedAction.HOLD
        elif score >= 60:
            status, action = PremiumResponseStatus.ACCEPTABLE, PremiumRecommendedAction.MONITOR
        elif score >= 40:
            status, action = PremiumResponseStatus.STALLING, PremiumRecommendedAction.TIGHTEN_SL
        elif score >= 20:
            status, action = PremiumResponseStatus.FAILING, PremiumRecommendedAction.EXIT
        else:
            status, action = PremiumResponseStatus.DANGEROUS, PremiumRecommendedAction.HARD_EXIT
        return PremiumResponse(
            premium_response_score=score,
            premium_response_status=status,
            premium_stall_count=snapshot.premium_stall_count,
            opposite_premium_strength=opposite.opposite_premium_strength_score,
            selected_premium_structure="ALIGNED" if snapshot.futures_aligned else "DIVERGING",
            spread_status="DANGEROUS" if (snapshot.spread_percent or 0) >= 3 else "USABLE",
            premium_failure_reason=reasons if score < 40 else [],
            recommended_action=action,
            reason=reasons or ["Selected premium response remains healthy."],
        )


class ActiveTimeStopEngine:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def evaluate(
        self,
        snapshot: ActiveTradeSnapshot,
        mfe_mae: MfeMaeSnapshot,
        premium: PremiumResponse,
    ) -> TimeStopPlan:
        if snapshot.selected_mode is TradeMode.SCALPING:
            deadline = self.settings.scalping_time_stop_seconds_max
            reached = snapshot.time_in_trade_seconds >= deadline
            current = snapshot.time_in_trade_seconds
            candles = None
        else:
            deadline = self.settings.trend_ride_time_stop_candles_max
            reached = snapshot.candles_in_trade >= deadline
            current = snapshot.candles_in_trade
            candles = deadline
        if not reached:
            status = (
                TimeStopStatus.PROGRESS_GOOD
                if mfe_mae.current_R >= 0.5
                else TimeStopStatus.WATCHING
            )
            action = TimeStopAction.HOLD
        elif mfe_mae.current_R >= 0.5 and premium.premium_response_status in {
            PremiumResponseStatus.STRONG,
            PremiumResponseStatus.ACCEPTABLE,
        }:
            status = (
                TimeStopStatus.EXTENDED_ONCE
                if not snapshot.time_stop_extended
                else TimeStopStatus.PROGRESS_GOOD
            )
            action = TimeStopAction.HOLD
        elif premium.premium_response_status in {
            PremiumResponseStatus.FAILING,
            PremiumResponseStatus.DANGEROUS,
        }:
            status, action = TimeStopStatus.EXIT_REQUIRED, TimeStopAction.EXIT
        else:
            status, action = TimeStopStatus.TRIGGERED, TimeStopAction.REASSESS
        return TimeStopPlan(
            deadline_seconds=deadline if snapshot.selected_mode is TradeMode.SCALPING else None,
            deadline_candles=candles,
            current_time_in_trade=current,
            status=status,
            action_if_no_progress=action,
            extension_allowed=(
                self.settings.allow_time_stop_extension_once and not snapshot.time_stop_extended
            ),
            extension_reason=(
                "One extension allowed because structure and premium remain strong."
                if status is TimeStopStatus.EXTENDED_ONCE
                else None
            ),
            hard_exit_after=deadline,
            reason=[f"Time-stop status is {status.value}."],
        )


class SpreadExitRiskEngine:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def evaluate(self, snapshot: ActiveTradeSnapshot) -> SpreadRiskDecision:
        spread = snapshot.spread_percent
        if spread is None:
            return SpreadRiskDecision(reason=["Spread is unavailable; do not fabricate liquidity."])
        if spread >= self.settings.spread_danger_percent:
            risk = SpreadExitRisk.DANGEROUS
            action = PremiumRecommendedAction.EXIT
        elif spread >= self.settings.spread_warning_percent * 1.5:
            risk = SpreadExitRisk.HIGH
            action = PremiumRecommendedAction.REDUCE_RISK
        elif spread >= self.settings.spread_warning_percent:
            risk = SpreadExitRisk.MODERATE
            action = PremiumRecommendedAction.MONITOR
        else:
            risk = SpreadExitRisk.LOW
            action = PremiumRecommendedAction.HOLD
        return SpreadRiskDecision(
            spread_exit_risk=risk,
            spread_entry_ok=risk in {SpreadExitRisk.LOW, SpreadExitRisk.MODERATE},
            spread_exit_warning=risk in {SpreadExitRisk.HIGH, SpreadExitRisk.DANGEROUS},
            recommended_action=action,
            confidence_impact=0 if risk is SpreadExitRisk.LOW else -10,
            reason=[f"Spread risk is {risk.value} at {spread:.2f}%."],
        )


class ExpiryAwareHoldingEngine:
    @staticmethod
    def evaluate(snapshot: ActiveTradeSnapshot, premium: PremiumResponse) -> ExpiryHoldingDecision:
        expiry_day = snapshot.days_to_expiry == 0
        if not expiry_day:
            return ExpiryHoldingDecision(reason=["No expiry-day holding restriction."])
        if (
            snapshot.selected_mode is TradeMode.TREND_RIDE
            and premium.premium_response_status
            not in {PremiumResponseStatus.STRONG, PremiumResponseStatus.ACCEPTABLE}
        ):
            return ExpiryHoldingDecision(
                expiry_holding_allowed=False,
                holding_adjustment="SCALP_OR_EXIT",
                max_hold_time=120,
                target_adjustment="REDUCE_EXTENSION",
                sl_adjustment="PROTECT_FASTER",
                confidence_impact=-20,
                reason=["Expiry-day dead premium is unsuitable for Trend Ride."],
            )
        return ExpiryHoldingDecision(
            holding_adjustment="STRICT_MONITORING",
            max_hold_time=180,
            target_adjustment="LIMIT_EXTENSION",
            sl_adjustment="PROTECT_FASTER",
            confidence_impact=-8,
            reason=["Expiry day requires a stricter holding window."],
        )


class DoNotTightenGuard:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def allowed(
        self,
        snapshot: ActiveTradeSnapshot,
        mfe_mae: MfeMaeSnapshot,
        premium: PremiumResponse,
    ) -> tuple[bool, list[str]]:
        if snapshot.data_quality in {DataQualityStatus.UNSAFE, DataQualityStatus.UNAVAILABLE}:
            return True, ["Safety override permits protection despite limited progress."]
        if premium.premium_response_status in {
            PremiumResponseStatus.FAILING,
            PremiumResponseStatus.DANGEROUS,
        }:
            return True, ["Premium failure permits early risk reduction."]
        threshold = (
            self.settings.breakeven_minimum_R
            if snapshot.selected_mode is TradeMode.SCALPING
            else max(1.3, self.settings.breakeven_minimum_R)
        )
        if mfe_mae.best_R < threshold:
            return False, [
                f"Breakeven blocked before {threshold:.1f}R; current best is {mfe_mae.best_R:.2f}R."
            ]
        return True, [f"Trade has proved at least {threshold:.1f}R."]


class AdaptiveSLPhaseEngine:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.guard = DoNotTightenGuard(settings)

    def evaluate(
        self,
        snapshot: ActiveTradeSnapshot,
        mfe_mae: MfeMaeSnapshot,
        premium: PremiumResponse,
    ) -> AdaptiveSLDecision:
        if (
            premium.premium_response_status
            in {
                PremiumResponseStatus.FAILING,
                PremiumResponseStatus.DANGEROUS,
            }
            or mfe_mae.profit_given_back > mfe_mae.mfe * 0.5 > 0
        ):
            phase = AdaptiveSLPhase.EXIT_PROTECTION
        elif mfe_mae.best_R >= 2 and snapshot.selected_mode is TradeMode.TREND_RIDE:
            phase = AdaptiveSLPhase.TREND_TRAIL
        elif mfe_mae.best_R >= 1.5:
            phase = AdaptiveSLPhase.PROFIT_LOCKED
        elif mfe_mae.best_R >= 1.2:
            phase = AdaptiveSLPhase.BREAKEVEN_ZONE
        elif mfe_mae.best_R >= 0.7:
            phase = AdaptiveSLPhase.RISK_REDUCED
        elif mfe_mae.best_R >= 0.25:
            phase = AdaptiveSLPhase.TRADE_PROVING
        else:
            phase = AdaptiveSLPhase.INITIAL_RISK
        allowed, guard_reason = self.guard.allowed(snapshot, mfe_mae, premium)
        if snapshot.modifications_used >= self.settings.modification_hard_limit:
            allowed = False
            guard_reason.append("Strategy modification hard limit reached.")
        trigger = None
        limit_price = None
        if allowed and phase not in {AdaptiveSLPhase.INITIAL_RISK, AdaptiveSLPhase.TRADE_PROVING}:
            if phase is AdaptiveSLPhase.BREAKEVEN_ZONE:
                trigger = snapshot.entry_price
            elif phase in {AdaptiveSLPhase.PROFIT_LOCKED, AdaptiveSLPhase.TREND_TRAIL}:
                trigger = max(
                    snapshot.entry_price,
                    snapshot.current_price
                    - (snapshot.entry_price - snapshot.initial_sl_trigger) * 0.5,
                )
            else:
                trigger = max(
                    snapshot.initial_sl_trigger,
                    snapshot.current_price
                    - (snapshot.entry_price - snapshot.initial_sl_trigger) * 0.75,
                )
            trigger = round(trigger / snapshot.tick_size) * snapshot.tick_size
            limit_price = trigger - snapshot.tick_size
        instruction = Module3Instruction(
            instruction_type=(
                InstructionType.MODIFY_PROTECTIVE_SL
                if allowed and trigger is not None
                else InstructionType.NO_ACTION
            ),
            side=snapshot.side,
            order_role="PROTECTIVE_SL",
            intended_action="Future Module 3 may revalidate a protective SL modification.",
            urgency=ExitUrgency.NORMAL,
            protective_sl_plan={"trigger": trigger, "limit": limit_price},
            max_exit_modifications=self.settings.modification_hard_limit,
            reason_summary=guard_reason,
        )
        return AdaptiveSLDecision(
            current_phase=phase,
            next_phase=phase,
            transition_allowed=allowed,
            transition_reason=[f"Adaptive SL phase is {phase.value}."],
            sl_modification_allowed=allowed and trigger is not None,
            recommended_sl_trigger=trigger,
            recommended_sl_limit=limit_price,
            do_not_tighten_reason=[] if allowed else guard_reason,
            module3_modify_instruction=instruction,
            warnings=(
                ["Modification warning threshold reached."]
                if snapshot.modifications_used >= self.settings.modification_warning_threshold
                else []
            ),
        )


class ExitHierarchyEngine:
    PRIORITY = {
        ExitReason.EMERGENCY_EXIT: 1,
        ExitReason.HARD_INVALIDATION_EXIT: 2,
        ExitReason.BROKER_PROTECTIVE_SL_HIT: 3,
        ExitReason.DATA_OR_ORDER_UNSAFE_EXIT: 4,
        ExitReason.PREMIUM_FAILURE_EXIT: 5,
        ExitReason.MARKET_BEHAVIOUR_REVERSAL_EXIT: 6,
        ExitReason.TIME_STOP_EXIT: 7,
        ExitReason.TARGET_REACHED_EXIT: 8,
        ExitReason.TRAILING_STOP_EXIT: 9,
        ExitReason.END_OF_DAY_SQUARE_OFF: 10,
        ExitReason.MANUAL_EXIT: 11,
    }

    def evaluate(
        self,
        snapshot: ActiveTradeSnapshot,
        premium: PremiumResponse,
        time_stop: TimeStopPlan,
        spread: SpreadRiskDecision,
    ) -> ExitDecision:
        candidates: list[tuple[ExitReason, str, bool]] = []
        if snapshot.emergency:
            candidates.append((ExitReason.EMERGENCY_EXIT, "Emergency flag is active.", True))
        if snapshot.thesis_invalidated:
            candidates.append(
                (ExitReason.HARD_INVALIDATION_EXIT, "Trade thesis is invalidated.", True)
            )
        if snapshot.broker_sl_hit:
            candidates.append(
                (ExitReason.BROKER_PROTECTIVE_SL_HIT, "Broker protective SL is reported hit.", True)
            )
        if (
            snapshot.data_quality in {DataQualityStatus.UNSAFE, DataQualityStatus.UNAVAILABLE}
            or not snapshot.protective_sl_active
        ):
            candidates.append(
                (
                    ExitReason.DATA_OR_ORDER_UNSAFE_EXIT,
                    "Data or protective-order state is unsafe.",
                    True,
                )
            )
        if premium.premium_response_status in {
            PremiumResponseStatus.FAILING,
            PremiumResponseStatus.DANGEROUS,
        }:
            candidates.append(
                (
                    ExitReason.PREMIUM_FAILURE_EXIT,
                    "Selected premium response failed.",
                    premium.premium_response_status is PremiumResponseStatus.DANGEROUS,
                )
            )
        if snapshot.market_reversed:
            candidates.append(
                (
                    ExitReason.MARKET_BEHAVIOUR_REVERSAL_EXIT,
                    "Market Behaviour reversed against the thesis.",
                    False,
                )
            )
        if time_stop.status is TimeStopStatus.EXIT_REQUIRED:
            candidates.append((ExitReason.TIME_STOP_EXIT, "Time stop requires exit.", False))
        if snapshot.target_price is not None and snapshot.current_price >= snapshot.target_price:
            candidates.append((ExitReason.TARGET_REACHED_EXIT, "Primary target is reached.", False))
        if spread.spread_exit_risk is SpreadExitRisk.DANGEROUS:
            candidates.append((ExitReason.SPREAD_DANGEROUS_EXIT, "Spread is dangerous.", True))
        if snapshot.end_of_day:
            candidates.append(
                (ExitReason.END_OF_DAY_SQUARE_OFF, "End-of-day strategy boundary reached.", False)
            )
        if snapshot.manual_exit_requested:
            candidates.append((ExitReason.MANUAL_EXIT, "User requested manual exit.", False))
        if not candidates:
            return ExitDecision(
                reason=["No exit condition outranks HOLD."],
                data_quality_at_exit=snapshot.data_quality,
            )
        reason, text, hard = min(candidates, key=lambda item: self.PRIORITY.get(item[0], 4))
        priority = self.PRIORITY.get(reason, 4)
        urgency = (
            ExitUrgency.IMMEDIATE
            if priority <= 3 or hard
            else ExitUrgency.FAST
            if priority <= 6
            else ExitUrgency.NORMAL
        )
        instruction_type = (
            InstructionType.REQUEST_EMERGENCY_EXIT
            if urgency is ExitUrgency.IMMEDIATE
            else InstructionType.EXIT_FAST_USING_AGGRESSIVE_SELL_LIMIT
            if urgency is ExitUrgency.FAST
            else InstructionType.EXIT_USING_CONTROLLED_SELL_LIMIT
        )
        instruction = Module3Instruction(
            instruction_type=instruction_type,
            side=snapshot.side,
            order_role="EXIT",
            intended_action="Future Module 3 may validate a controlled exit.",
            urgency=urgency,
            entry_limit_price_plan=snapshot.best_bid or snapshot.current_price,
            reason_summary=[text],
        )
        return ExitDecision(
            exit_required=True,
            exit_reason=reason,
            exit_priority=priority,
            exit_urgency=urgency,
            hard_exit=hard,
            module3_instruction=instruction,
            reason=[text],
            confirmation_required=not hard,
            cancel_target_first=True,
            data_quality_at_exit=snapshot.data_quality,
        )


class ActiveTradeManager:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.time_stop = ActiveTimeStopEngine(settings)
        self.spread = SpreadExitRiskEngine(settings)
        self.sl_phase = AdaptiveSLPhaseEngine(settings)
        self.exit = ExitHierarchyEngine()
        self.partial = PartialExitDecisionEngine(settings)

    def manage(self, snapshot: ActiveTradeSnapshot) -> TradeManagementDecision:
        mfe_mae = MfeMaeTracker.update(snapshot)
        opposite = OppositePremiumStrengthEngine.evaluate(snapshot)
        premium = ActivePremiumResponseEngine.evaluate(snapshot, opposite)
        time_stop = self.time_stop.evaluate(snapshot, mfe_mae, premium)
        spread = self.spread.evaluate(snapshot)
        expiry = ExpiryAwareHoldingEngine.evaluate(snapshot, premium)
        sl_phase = self.sl_phase.evaluate(snapshot, mfe_mae, premium)
        partial = self.partial.plan(snapshot.selected_lots, mfe_mae.current_R)
        exit_decision = self.exit.evaluate(snapshot, premium, time_stop, spread)
        thesis_status = (
            ThesisStatus.DATA_UNSAFE
            if snapshot.data_quality in {DataQualityStatus.UNSAFE, DataQualityStatus.UNAVAILABLE}
            else ThesisStatus.INVALIDATED
            if snapshot.thesis_invalidated
            else ThesisStatus.WEAKENING
            if premium.premium_response_status
            in {PremiumResponseStatus.STALLING, PremiumResponseStatus.FAILING}
            else ThesisStatus.HEALTHY
        )
        warning = (
            TradeWarningState.HARD_EXIT
            if exit_decision.hard_exit
            else TradeWarningState.SOFT_WARNING
            if premium.premium_response_status is PremiumResponseStatus.STALLING
            or spread.spread_exit_warning
            else TradeWarningState.NONE
        )
        instruction = (
            exit_decision.module3_instruction
            if exit_decision.exit_required
            else sl_phase.module3_modify_instruction
        )
        reasons = list(
            dict.fromkeys(
                premium.reason
                + time_stop.reason
                + spread.reason
                + expiry.reason
                + exit_decision.reason
            )
        )
        return TradeManagementDecision(
            active_trade_id=snapshot.active_trade_id,
            thesis_status=thesis_status,
            premium_response=premium,
            time_stop_status=time_stop,
            sl_phase_decision=sl_phase,
            mfe_mae_snapshot=mfe_mae,
            partial_exit_decision=partial,
            expiry_holding_decision=expiry,
            spread_exit_risk=spread,
            trade_warning_state=warning,
            exit_decision=exit_decision,
            module3_instruction=instruction,
            reason_summary=reasons,
            user_explanation=(
                f"{thesis_status.value}: {exit_decision.exit_reason.value}"
                if exit_decision.exit_required
                else (
                    f"{thesis_status.value}: continue management in {sl_phase.current_phase.value}."
                )
            ),
        )
