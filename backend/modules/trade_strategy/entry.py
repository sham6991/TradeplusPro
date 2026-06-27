"""Entry classification, contract/zone gates, suitability, quality, and readiness."""

from __future__ import annotations

from datetime import date

from app.settings import Settings
from backend.contracts.trade_strategy import (
    ContractValidation,
    EntryReadiness,
    EntryType,
    EntryUrgency,
    ModeSuitability,
    PremiumRecommendedAction,
    PremiumResponse,
    PremiumResponseStatus,
    StrategyRiskDecision,
    StrategyRiskState,
    TradeMode,
    TradeQualityGrade,
    TradeStrategyContext,
    TradeThesis,
    TradeZoneDecision,
    TradeZoneStatus,
)
from backend.core.enums import AppMode, DataQualityStatus, TradePermission, TradeSide


class EntryTypeClassifier:
    def classify(self, context: TradeStrategyContext) -> tuple[EntryType, list[str]]:
        market = context.market_decision
        playbook = (market.active_playbook or "").upper()
        regime = market.market_regime.upper()
        sub = market.market_sub_regime.upper()
        mapping = (
            ("FAILED_BREAKOUT", EntryType.FAILED_BREAKOUT_REVERSAL_ENTRY),
            ("FAILED_BREAKDOWN", EntryType.FAILED_BREAKDOWN_REVERSAL_ENTRY),
            ("OR_BREAKOUT", EntryType.OPENING_RANGE_BREAKOUT_ENTRY),
            ("OR_BREAKDOWN", EntryType.OPENING_RANGE_BREAKDOWN_ENTRY),
            ("COMPRESSION_BREAKOUT", EntryType.COMPRESSION_BREAKOUT_ENTRY),
            ("COMPRESSION_BREAKDOWN", EntryType.COMPRESSION_BREAKDOWN_ENTRY),
            ("GAP_FADE", EntryType.GAP_FILL_REVERSAL_ENTRY),
            ("GAP_AND_GO", EntryType.GAP_HOLD_ENTRY),
            ("VWAP_RECLAIM", EntryType.VWAP_RECLAIM_ENTRY),
            ("VWAP_REJECT", EntryType.VWAP_REJECTION_ENTRY),
            ("PULLBACK", EntryType.PULLBACK_ENTRY),
            ("RETEST", EntryType.RETEST_ENTRY),
            ("BREAKOUT", EntryType.BREAKOUT_ENTRY),
            ("BREAKDOWN", EntryType.BREAKOUT_ENTRY),
            ("TREND", EntryType.TREND_CONTINUATION_ENTRY),
            ("RANGE_EDGE", EntryType.RANGE_EDGE_REVERSAL_ENTRY),
        )
        evidence = playbook
        for token, entry_type in mapping:
            if token in evidence:
                return entry_type, [
                    f"Module 1 playbook/regime evidence contains {token}.",
                    f"Selected side is {context.selected_side.value}.",
                ]
        evidence = " ".join((regime, sub))
        for token, entry_type in mapping:
            if token in evidence:
                return entry_type, [
                    f"Module 1 regime evidence contains {token}.",
                    f"Selected side is {context.selected_side.value}.",
                ]
        candles = context.futures_candles
        if len(candles) >= 3:
            last = candles[-1]
            prior_high = max(item.high for item in candles[-3:-1])
            prior_low = min(item.low for item in candles[-3:-1])
            if last.close > prior_high:
                return EntryType.BREAKOUT_ENTRY, ["Closed futures candle broke recent highs."]
            if last.close < prior_low:
                return EntryType.BREAKOUT_ENTRY, ["Closed futures candle broke recent lows."]
        return EntryType.NO_VALID_ENTRY, ["No supported entry pattern is confirmed."]


class SelectedContractStrategyValidator:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def validate(self, context: TradeStrategyContext) -> ContractValidation:
        instrument = context.selected_contract
        tick = context.selected_tick
        reasons: list[str] = []
        if instrument is None:
            reasons.append("Selected contract metadata is missing.")
            return ContractValidation(reasons=reasons)
        expected = context.selected_side.value
        instrument_type = (instrument.instrument_type or "").upper()
        side_matches = expected in instrument_type or instrument.tradingsymbol.upper().endswith(
            expected
        )
        if not side_matches:
            reasons.append("Selected contract CE/PE type does not match Module 1 side.")
        if instrument.is_expired or (
            instrument.expiry is not None and instrument.expiry < date.today()
        ):
            reasons.append("Selected contract is expired.")
        if not instrument.tradingsymbol:
            reasons.append("Selected contract has no tradingsymbol.")
        if instrument.lot_size is None:
            reasons.append("Selected contract has no lot size.")
        if instrument.tick_size is None:
            reasons.append("Selected contract has no tick size.")
        if tick is None or tick.last_price is None:
            reasons.append("Selected contract has no latest premium.")
        spread_ok = bool(
            tick is not None
            and (
                tick.spread_percent is None
                or tick.spread_percent < self.settings.spread_danger_percent
            )
        )
        if not spread_ok:
            reasons.append("Selected contract spread is dangerous.")
        if tick is not None and tick.exchange_timestamp is None and tick.last_trade_time is None:
            reasons.append("Selected premium has no market timestamp.")
        depth_available = bool(
            tick is not None and tick.depth and tick.depth.get("buy") and tick.depth.get("sell")
        )
        premium_usable = bool(tick and tick.last_price and tick.last_price > 0)
        quantity = (instrument.lot_size or 0) * context.selected_lots
        return ContractValidation(
            valid=not reasons,
            instrument_key=instrument.instrument_key,
            side_matches=side_matches,
            spread_ok=spread_ok,
            depth_available=depth_available,
            premium_usable=premium_usable,
            quantity=quantity,
            reasons=reasons or ["Selected user contract is usable."],
        )


class TradeZoneEngine:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def evaluate(self, context: TradeStrategyContext, entry_type: EntryType) -> TradeZoneDecision:
        tick = context.selected_tick
        market = context.market_decision
        if tick is None or tick.last_price is None:
            return TradeZoneDecision(
                status=TradeZoneStatus.UNKNOWN,
                reason=["Selected premium is unavailable."],
            )
        if market.no_chase_context.get("no_chase_triggered"):
            return TradeZoneDecision(
                status=TradeZoneStatus.EXTENDED,
                reference_price=tick.last_price,
                reason=["Module 1 no-chase gate reports an extended move."],
            )
        if context.signal_age_seconds > self.settings.max_entry_signal_age_seconds:
            return TradeZoneDecision(
                status=TradeZoneStatus.TOO_LATE,
                reference_price=tick.last_price,
                reason=["Entry signal exceeded its maximum age."],
            )
        candles = context.selected_candles
        trigger = context.manual_entry_trigger
        if trigger is None and candles:
            trigger = (
                max(item.high for item in candles[-3:])
                if entry_type
                in {
                    EntryType.BREAKOUT_ENTRY,
                    EntryType.OPENING_RANGE_BREAKOUT_ENTRY,
                    EntryType.MOMENTUM_SCALP_ENTRY,
                }
                else candles[-1].close
            )
        if trigger is None:
            return TradeZoneDecision(
                status=TradeZoneStatus.IN_VALID_ZONE,
                reference_price=tick.last_price,
                trigger_price=tick.last_price,
                distance_ticks=0,
                reason=["Current premium is the only safe available entry reference."],
            )
        tick_size = context.selected_contract.tick_size if context.selected_contract else None
        tick_size = tick_size or 0.05
        distance_ticks = abs(tick.last_price - trigger) / tick_size
        if distance_ticks <= self.settings.entry_zone_tolerance_ticks:
            status = TradeZoneStatus.IN_VALID_ZONE
        elif distance_ticks <= self.settings.entry_zone_tolerance_ticks * 2:
            status = TradeZoneStatus.NEAR_VALID_ZONE
        elif tick.last_price > trigger:
            status = TradeZoneStatus.EXTENDED
        else:
            status = TradeZoneStatus.TOO_EARLY
        return TradeZoneDecision(
            status=status,
            reference_price=tick.last_price,
            trigger_price=trigger,
            distance_ticks=round(distance_ticks, 2),
            reason=[f"Premium is {distance_ticks:.1f} ticks from the strategy trigger."],
        )


class PremiumResponseEngine:
    def evaluate_pre_entry(self, context: TradeStrategyContext) -> PremiumResponse:
        tick = context.selected_tick
        candles = context.selected_candles
        if tick is None or tick.last_price is None:
            return PremiumResponse(
                premium_response_status=PremiumResponseStatus.FAILING,
                premium_failure_reason=["Selected premium is unavailable."],
                recommended_action=PremiumRecommendedAction.EXIT,
                reason=["Premium response cannot be validated."],
            )
        score = 55.0
        reasons: list[str] = []
        if tick.spread_percent is not None:
            if tick.spread_percent >= 3:
                score -= 35
                reasons.append("Premium spread is dangerously wide.")
            elif tick.spread_percent >= 1.5:
                score -= 15
                reasons.append("Premium spread is wider than preferred.")
            else:
                score += 10
                reasons.append("Premium spread is tight.")
        if len(candles) >= 2:
            change = candles[-1].close - candles[-2].close
            if change > 0:
                score += 20
                reasons.append("Selected premium is expanding.")
            elif change == 0:
                score -= 10
                reasons.append("Selected premium is flat.")
            else:
                score -= 20
                reasons.append("Selected premium is weakening.")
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
            selected_premium_structure="USABLE" if candles else "TICK_ONLY",
            spread_status="KNOWN" if tick.spread_percent is not None else "UNKNOWN",
            premium_failure_reason=reasons
            if status
            in {
                PremiumResponseStatus.FAILING,
                PremiumResponseStatus.DANGEROUS,
            }
            else [],
            recommended_action=action,
            reason=reasons or ["Selected premium is available but structure history is limited."],
        )


class ModeSuitabilityChecker:
    def evaluate(
        self, context: TradeStrategyContext, premium: PremiumResponse
    ) -> tuple[ModeSuitability, list[str]]:
        market = context.market_decision
        reasons: list[str] = []
        if context.selected_mode is TradeMode.SCALPING:
            if market.market_regime in {"CHOP", "NO_TRADE"}:
                reasons.append("Scalping is unsuitable in erratic/no-trade structure.")
            if premium.premium_response_status in {
                PremiumResponseStatus.FAILING,
                PremiumResponseStatus.DANGEROUS,
            }:
                reasons.append("Selected premium is not responding for a scalp.")
            if (
                context.selected_tick
                and (context.selected_tick.spread_percent or 0)
                >= self.settings.spread_warning_percent
            ):
                reasons.append("Spread is too wide for efficient scalping.")
        else:
            if market.market_regime in {"RANGE", "CHOP", "NO_TRADE", "TRAP"}:
                reasons.append("Trend Ride requires clean directional structure.")
            if "RANGE_CENTER" in market.market_sub_regime:
                reasons.append("Range-center location is unsuitable for Trend Ride.")
            if market.expiry_theta_context.get("theta_risk") in {"HIGH", "EXTREME"}:
                reasons.append("Expiry/theta risk is too high for patient holding.")
            if premium.premium_response_status in {
                PremiumResponseStatus.FAILING,
                PremiumResponseStatus.DANGEROUS,
            }:
                reasons.append("Premium response cannot support a Trend Ride.")
        if reasons:
            return ModeSuitability.UNSUITABLE, reasons
        if premium.premium_response_status is PremiumResponseStatus.STALLING:
            return ModeSuitability.WEAK, ["Mode is usable only with premium-response caution."]
        return ModeSuitability.SUITABLE, [
            f"{context.selected_mode.value} aligns with current structure and premium."
        ]

    def __init__(self, settings: Settings) -> None:
        self.settings = settings


class TradeQualityGrader:
    def grade(
        self,
        context: TradeStrategyContext,
        mode: ModeSuitability,
        contract: ContractValidation,
        zone: TradeZoneDecision,
        premium: PremiumResponse,
    ) -> tuple[TradeQualityGrade, float, list[str]]:
        market = context.market_decision
        score = market.final_confidence_score
        reasons = [f"Module 1 confidence contributes {score:.0f}/100."]
        if mode is ModeSuitability.SUITABLE:
            score += 8
            reasons.append("Selected mode is suitable.")
        elif mode is ModeSuitability.UNSUITABLE:
            score -= 30
        if contract.valid:
            score += 5
            reasons.append("Selected contract passed validation.")
        else:
            score -= 30
        if zone.status is TradeZoneStatus.IN_VALID_ZONE:
            score += 7
            reasons.append("Entry is in a valid zone.")
        elif zone.status in {TradeZoneStatus.EXTENDED, TradeZoneStatus.TOO_LATE}:
            score -= 25
        score += (premium.premium_response_score - 50) * 0.2
        score = round(max(0, min(100, score)), 2)
        if not contract.valid or mode is ModeSuitability.UNSUITABLE:
            grade = TradeQualityGrade.NO_TRADE
        elif score >= 92:
            grade = TradeQualityGrade.A_PLUS
        elif score >= 78:
            grade = TradeQualityGrade.A
        elif score >= 65:
            grade = TradeQualityGrade.B
        elif score >= 50:
            grade = TradeQualityGrade.C
        else:
            grade = TradeQualityGrade.NO_TRADE
        return grade, score, reasons


class StrategyRiskStateEngine:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def evaluate(self, context: TradeStrategyContext) -> StrategyRiskDecision:
        if context.daily_pnl <= -self.settings.daily_loss_lock_amount:
            return StrategyRiskDecision(
                strategy_risk_state=StrategyRiskState.DAILY_LOSS_LOCK,
                entry_allowed=False,
                required_quality_grade=TradeQualityGrade.A_PLUS,
                reason=["Daily loss lock is active."],
            )
        if context.trades_today >= self.settings.max_trades_before_overtrading_guard:
            return StrategyRiskDecision(
                strategy_risk_state=StrategyRiskState.OVERTRADING_RISK,
                entry_allowed=False,
                required_quality_grade=TradeQualityGrade.A_PLUS,
                reason=["Overtrading guard is active."],
            )
        if context.cooldown_remaining_minutes > 0:
            return StrategyRiskDecision(
                strategy_risk_state=StrategyRiskState.COOLDOWN,
                entry_allowed=False,
                required_quality_grade=TradeQualityGrade.A,
                cooldown_remaining=context.cooldown_remaining_minutes,
                reason=["Post-trade cooldown is active."],
            )
        if context.consecutive_losses > 0:
            return StrategyRiskDecision(
                strategy_risk_state=StrategyRiskState.AFTER_LOSS_CAUTION,
                entry_allowed=True,
                required_quality_grade=TradeQualityGrade.A,
                reason=["After-loss caution raises the required grade."],
            )
        if context.daily_pnl >= self.settings.profit_protection_amount:
            return StrategyRiskDecision(
                strategy_risk_state=StrategyRiskState.PROFIT_PROTECTION,
                entry_allowed=True,
                required_quality_grade=TradeQualityGrade.A,
                reason=["Profit protection blocks low-quality new trades."],
            )
        return StrategyRiskDecision()


class EntryDecisionEngine:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def readiness(
        self,
        context: TradeStrategyContext,
        thesis: TradeThesis,
        entry_type: EntryType,
        mode: ModeSuitability,
        grade: TradeQualityGrade,
        contract: ContractValidation,
        zone: TradeZoneDecision,
        premium: PremiumResponse,
        risk_state: StrategyRiskDecision,
        sl_valid: bool,
        rr_acceptable: bool,
    ) -> tuple[EntryReadiness, list[str], list[str]]:
        permission = context.market_decision.trade_permission
        blocks: list[str] = []
        missing: list[str] = []
        if permission is TradePermission.NO_TRADE:
            blocks.append("Module 1 permission is NO_TRADE.")
        elif permission is TradePermission.WAIT:
            blocks.append("Module 1 permission is WAIT.")
        expected = (
            TradeSide.CE
            if permission in {TradePermission.READY_CE, TradePermission.WATCH_CE}
            else TradeSide.PE
            if permission in {TradePermission.READY_PE, TradePermission.WATCH_PE}
            else TradeSide.NONE
        )
        if expected is not TradeSide.NONE and context.selected_side is not expected:
            blocks.append("Selected side does not match Module 1 permission.")
        if not thesis.thesis_valid:
            blocks.append("Trade thesis is invalid or missing.")
        if entry_type is EntryType.NO_VALID_ENTRY:
            blocks.append("No valid entry type.")
        if mode is ModeSuitability.UNSUITABLE:
            blocks.append("Selected trade mode is unsuitable.")
        if grade in {TradeQualityGrade.C, TradeQualityGrade.NO_TRADE}:
            blocks.append(f"Trade quality {grade.value} is below threshold.")
        if grade is TradeQualityGrade.B and context.app_mode is AppMode.REAL:
            blocks.append("B-grade trades are blocked in real mode.")
        if not contract.valid:
            blocks.extend(contract.reasons)
        if zone.status in {
            TradeZoneStatus.EXTENDED,
            TradeZoneStatus.TOO_LATE,
            TradeZoneStatus.INVALID_ZONE,
            TradeZoneStatus.UNKNOWN,
        }:
            blocks.append(f"Trade zone is {zone.status.value}.")
        elif zone.status in {TradeZoneStatus.NEAR_VALID_ZONE, TradeZoneStatus.TOO_EARLY}:
            missing.append("Wait for price to enter the valid zone.")
        if context.market_decision.data_quality_status in {
            DataQualityStatus.UNSAFE,
            DataQualityStatus.UNAVAILABLE,
        }:
            blocks.append("Module 1 data quality is unsafe.")
        if premium.premium_response_status in {
            PremiumResponseStatus.FAILING,
            PremiumResponseStatus.DANGEROUS,
        }:
            blocks.append("Selected premium response is failing.")
        if context.active_trade_exists or context.pending_entry_exists:
            blocks.append("An active trade or pending entry already exists.")
        if not risk_state.entry_allowed:
            blocks.extend(risk_state.reason)
        if not sl_valid:
            blocks.append("A valid protective SL plan could not be created.")
        if not rr_acceptable:
            blocks.append("Reward-risk plan is unacceptable.")
        if blocks:
            return EntryReadiness.BLOCKED, list(dict.fromkeys(blocks)), missing
        if permission in {TradePermission.WATCH_CE, TradePermission.WATCH_PE}:
            return EntryReadiness.WATCH, [], ["Module 1 remains WATCH only."]
        if missing or mode is ModeSuitability.WEAK:
            return EntryReadiness.WATCH, [], missing or ["Mode suitability remains weak."]
        return EntryReadiness.READY, [], []

    def urgency(
        self,
        context: TradeStrategyContext,
        readiness: EntryReadiness,
        entry_type: EntryType,
        premium: PremiumResponse,
        zone: TradeZoneDecision,
    ) -> EntryUrgency:
        if readiness is not EntryReadiness.READY:
            return EntryUrgency.WAIT
        if entry_type in {EntryType.PULLBACK_ENTRY, EntryType.RETEST_ENTRY}:
            return EntryUrgency.PATIENT
        if (
            entry_type
            in {
                EntryType.BREAKOUT_ENTRY,
                EntryType.OPENING_RANGE_BREAKOUT_ENTRY,
                EntryType.OPENING_RANGE_BREAKDOWN_ENTRY,
                EntryType.MOMENTUM_SCALP_ENTRY,
            }
            and premium.premium_response_status is PremiumResponseStatus.STRONG
            and zone.status is TradeZoneStatus.IN_VALID_ZONE
        ):
            return EntryUrgency.FAST
        return EntryUrgency.NORMAL
