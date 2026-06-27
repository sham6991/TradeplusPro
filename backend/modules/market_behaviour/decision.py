"""Deterministic permission composition and user-facing reasoning."""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime

from app.settings import Settings
from backend.contracts.backtesting import CanonicalCandle
from backend.contracts.market_behaviour import (
    BiasDecayStatus,
    BiasDirection,
    BiasStrength,
    MarketBehaviourDecision,
    MarketRegime,
)
from backend.contracts.market_context import MarketContextSnapshot
from backend.contracts.market_reasoning import MarketReasoningSnapshot
from backend.contracts.playbooks import PlaybookPermission
from backend.core.enums import DataQualityStatus, TradePermission, TradeSide
from backend.modules.market_behaviour.filters import (
    ConfidenceCapEngine,
    EventRiskFilter,
    ExpiryThetaContextEngine,
    MarketBehaviourDataGate,
    NoChaseEngine,
    SectorLeadershipEngine,
    TrapDetectionEngine,
    WeightedBreadthEngine,
)
from backend.modules.market_behaviour.premarket import PreMarketContextEngine
from backend.modules.market_behaviour.session_context import (
    GapBehaviourEngine,
    OpeningRangeEngine,
)
from backend.modules.market_behaviour.structure import (
    BiasContext,
    KeyLevelContext,
    KeyLevelEngine,
    MarketBiasEngine,
    MarketPlaybookClassifier,
    MarketRegimeClassifier,
    TrendStructureEngine,
    VolatilityContextEngine,
)


class MarketDecisionEngine:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.data_gate = MarketBehaviourDataGate(settings)
        self.premarket = PreMarketContextEngine()
        self.gap = GapBehaviourEngine()
        self.opening_range = OpeningRangeEngine(settings)
        self.levels = KeyLevelEngine()
        self.trend = TrendStructureEngine()
        self.volatility = VolatilityContextEngine()
        self.breadth = WeightedBreadthEngine()
        self.sectors = SectorLeadershipEngine()
        self.event = EventRiskFilter()
        self.expiry = ExpiryThetaContextEngine(settings)
        self.traps = TrapDetectionEngine()
        self.no_chase = NoChaseEngine(settings)
        self.regime = MarketRegimeClassifier()
        self.bias = MarketBiasEngine()
        self.playbook = MarketPlaybookClassifier()
        self.caps = ConfidenceCapEngine()
        self.locked_bias: BiasDirection | None = None
        self.bias_lock_time: datetime | None = None
        self.last_permission: TradePermission = TradePermission.NO_TRADE
        self.last_permission_time: datetime | None = None

    def evaluate(
        self, context: MarketContextSnapshot
    ) -> tuple[MarketBehaviourDecision, MarketReasoningSnapshot, dict[str, object]]:
        trace = ["context", "data_gate", "session_phase"]
        data_gate = self.data_gate.evaluate(
            futures_candles=context.futures_1m_candles,
            data_quality_score=context.data_quality_score,
            candle_quality_summary=context.candle_quality_summary,
            freshness_status=context.freshness_status,
            backlog_state=context.backlog_state,
            source_mode=context.source_mode,
            backtest_reliability_score=context.backtest_reliability_score,
        )
        premarket = self.premarket.evaluate(
            previous_high=context.previous_day_high,
            previous_low=context.previous_day_low,
            previous_close=context.previous_day_close,
            current_open=(
                context.futures_1m_candles[0].open
                if context.futures_1m_candles
                else context.current_day_open
            ),
        )
        gap = self.gap.evaluate(
            context.futures_1m_candles,
            previous_close=context.previous_day_close,
            previous_high=context.previous_day_high,
            previous_low=context.previous_day_low,
        )
        opening = self.opening_range.evaluate(context.futures_1m_candles, context.generated_at)
        levels = self.levels.evaluate(
            context.futures_1m_candles,
            opening,
            previous_high=context.previous_day_high,
            previous_low=context.previous_day_low,
            previous_close=context.previous_day_close,
            vwap=context.vwap,
            manual_levels=context.manually_configured_levels,
        )
        trend = self.trend.evaluate(context.futures_1m_candles)
        volatility = self.volatility.evaluate(context.futures_1m_candles, opening)
        breadth = self.breadth.evaluate(context.breadth_snapshot)
        bank_direction = self._bank_direction(
            context.banknifty_1m_candles,
            trend.short_term_trend,
        )
        primary_hint = (
            "CE"
            if trend.short_term_trend == "UP"
            else "PE"
            if trend.short_term_trend == "DOWN"
            else "NONE"
        )
        sectors = self.sectors.evaluate(
            context.sector_snapshot,
            primary_direction=primary_hint,
            banknifty_direction=bank_direction,
        )
        event = self.event.evaluate(context.event_risk_level, context.event_name)
        expiry = self.expiry.evaluate(context.generated_at, context.selected_option_expiry)
        trap = self.traps.evaluate(context.futures_1m_candles, opening, gap)
        no_chase = self.no_chase.evaluate(
            context.futures_1m_candles,
            levels,
            opening,
            vwap=context.vwap,
        )
        regime, sub_regime = self.regime.classify(
            trend,
            opening,
            gap,
            volatility,
            trap_detected=trap.trap_detected,
        )
        bias = self.bias.evaluate(
            regime,
            trend,
            levels,
            gap,
            breadth_direction=breadth.breadth_direction,
            sector_score=sectors.sector_alignment_score if sectors.leadership_available else None,
            banknifty_direction=bank_direction,
        )
        bias, lock_reason = self._apply_bias_lock(
            bias, trap.trap_detected, context.market_open, context.generated_at
        )
        playbook = self.playbook.classify(
            regime,
            bias,
            opening,
            trap_detected=trap.trap_detected,
            event_block=event.blocks_all_trades,
            data_unsafe=data_gate.blocked,
            no_chase=no_chase.no_chase_triggered,
        )
        trace.extend(
            [
                "gap",
                "opening_range",
                "key_levels",
                "trend_structure",
                "volatility",
                "breadth",
                "sector_leadership",
                "event_risk",
                "expiry_theta",
                "trap",
                "no_chase",
                "regime",
                "bias",
                "playbook",
                "confidence",
            ]
        )
        raw, breakdown = self._raw_confidence(
            playbook.confidence_base,
            bias.bias_strength,
            gap.confidence_impact,
            breadth.confidence_impact,
            sectors.confidence_impact,
            volatility.volatility_confidence_impact,
            context.data_quality_score,
        )
        session_phase = context.session_phase.value
        closed_block = not context.market_open
        hard_blocks = list(data_gate.block_reasons)
        if closed_block:
            hard_blocks.append(f"Market session is {session_phase}.")
        if event.blocks_all_trades:
            hard_blocks.extend(event.reason_summary)
        if trap.blocks_all_trades:
            hard_blocks.extend(trap.reason_summary)
        final, cap, cap_reasons = self.caps.apply(
            raw,
            regime=regime,
            session_phase=session_phase,
            data_gate=data_gate,
            event=event,
            expiry=expiry,
            trap=trap,
            no_chase=no_chase,
            breadth=breadth,
            sectors=sectors,
            volatility=volatility,
            directional_level_conflict=self._directional_level_conflict(
                bias.bias_direction, levels, context.futures_1m_candles
            ),
            playbook_cap=playbook.confidence_cap,
            settings=self.settings,
        )
        if closed_block:
            final, cap = 0, 0
            cap_reasons.append("Market is closed.")
        if self.settings.block_ready_before_opening_range_complete and not opening.complete:
            cap = min(cap, self.settings.opening_volatility_confidence_cap)
            final = min(final, cap)
            cap_reasons.append("Opening range is incomplete.")
        permission = self._permission(
            final,
            bias.bias_direction,
            playbook.playbook_permission,
            hard_blocks=hard_blocks,
            blocks_ready=(
                event.blocks_ready
                or expiry.blocks_ready
                or trap.blocks_ready
                or no_chase.blocks_ready
                or not data_gate.data_safe_for_ready
                or bool(playbook.missing_confirmations)
            ),
        )
        decay = self._decay_permission(permission, context.generated_at)
        if decay in {BiasDecayStatus.STALE, BiasDecayStatus.EXPIRED}:
            permission = TradePermission.WAIT
            cap_reasons.append("Permission expired before confirmation.")
        side = (
            TradeSide.CE
            if bias.bias_direction is BiasDirection.CE
            else TradeSide.PE
            if bias.bias_direction is BiasDirection.PE
            else TradeSide.NONE
        )
        grade = self.caps.grade(final, bool(hard_blocks))
        positive = bias.ce_factors if side is TradeSide.CE else bias.pe_factors
        negative = (
            bias.conflict_factors + data_gate.cap_reasons + trap.reason_summary
            if trap.trap_detected
            else bias.conflict_factors + data_gate.cap_reasons
        )
        decision = MarketBehaviourDecision(
            generated_at=context.generated_at,
            source_mode=context.source_mode,
            session_phase=session_phase,
            market_state="BLOCKED" if hard_blocks else "ANALYZED",
            market_regime=regime.value,
            market_sub_regime=sub_regime.value,
            active_playbook=playbook.active_playbook.value,
            playbook_permission=playbook.playbook_permission.value,
            preferred_side=side,
            trade_permission=permission,
            raw_confidence_score=raw,
            confidence_cap=cap,
            final_confidence_score=final,
            confidence_grade=grade,
            confidence_score_breakdown=breakdown,
            bias_direction=bias.bias_direction,
            bias_strength=bias.bias_strength,
            bias_locked=self.locked_bias is not None,
            bias_lock_reason=lock_reason,
            bias_decay_status=decay,
            premarket_context=premarket.dump(),
            gap_context=gap.dump(),
            opening_range_context=opening.dump(),
            key_level_context=levels.dump(),
            trend_structure_context=trend.dump(),
            breadth_context=breadth.dump(),
            sector_leadership_context=sectors.dump(),
            volatility_context=volatility.dump(),
            event_risk_context=event.dump(),
            expiry_theta_context=expiry.dump(),
            trap_context=trap.dump(),
            no_chase_context=no_chase.dump(),
            data_quality_status=self._quality_status(context.data_quality_score),
            data_quality_score=context.data_quality_score,
            readiness_blocks=hard_blocks,
            watch_reasons=playbook.reason_summary,
            ready_reasons=positive,
            no_trade_reasons=hard_blocks,
            confidence_cap_reasons=list(dict.fromkeys(cap_reasons)),
            confirmation_requirements=playbook.required_confirmations,
            reason_summary=list(
                dict.fromkeys(
                    hard_blocks
                    + playbook.reason_summary
                    + positive
                    + playbook.missing_confirmations
                )
            ),
            user_explanation=self._explanation(
                permission,
                side,
                regime,
                playbook.active_playbook.value,
                hard_blocks,
                playbook.missing_confirmations,
                cap_reasons,
            ),
            warnings=data_gate.warnings + breadth.warnings + sectors.warnings,
            no_trade_reason=(
                "; ".join(hard_blocks) if hard_blocks else "No complete market permission."
            ),
        )
        reasoning = MarketReasoningSnapshot(
            decision_id=decision.decision_id,
            generated_at=context.generated_at,
            headline=f"{permission.value}: {regime.value}",
            permission=permission,
            preferred_side=side,
            confidence=final,
            active_playbook=decision.active_playbook,
            top_positive_factors=positive[:5],
            top_negative_factors=negative[:5],
            missing_confirmations=playbook.missing_confirmations,
            block_reasons=hard_blocks,
            cap_reasons=decision.confidence_cap_reasons,
            what_to_wait_for=playbook.missing_confirmations,
            invalidation_conditions=playbook.invalidation_conditions,
            plain_english_summary=decision.user_explanation,
            module_trace=trace,
        )
        filters: dict[str, object] = {
            "data_gate": data_gate.dump(),
            "premarket": premarket.dump(),
            "event_risk": event.dump(),
            "expiry_theta": expiry.dump(),
            "trap": trap.dump(),
            "no_chase": no_chase.dump(),
            "confidence_caps": {
                "raw": raw,
                "cap": cap,
                "final": final,
                "reasons": decision.confidence_cap_reasons,
            },
        }
        self.last_permission = permission
        self.last_permission_time = context.generated_at
        return decision, reasoning, filters

    @staticmethod
    def _directional_level_conflict(
        bias: BiasDirection,
        levels: KeyLevelContext,
        candles: tuple[CanonicalCandle, ...],
    ) -> bool:
        if not candles:
            return False
        price = candles[-1].close
        if bias is BiasDirection.CE and levels.nearest_resistance is not None:
            return (levels.nearest_resistance - price) / price * 100 <= 0.15
        if bias is BiasDirection.PE and levels.nearest_support is not None:
            return (price - levels.nearest_support) / price * 100 <= 0.15
        return False

    def _apply_bias_lock(
        self,
        bias: BiasContext,
        trap_detected: bool,
        market_open: bool,
        now: datetime,
    ) -> tuple[BiasContext, str | None]:
        if not market_open or trap_detected:
            self.locked_bias = None
            self.bias_lock_time = None
            return bias, "Bias lock cleared by market close/trap invalidation."
        if not self.settings.bias_lock_enabled:
            return bias, None
        if (
            self.locked_bias is None
            and bias.bias_strength is BiasStrength.STRONG
            and bias.bias_direction in {BiasDirection.CE, BiasDirection.PE}
        ):
            self.locked_bias = bias.bias_direction
            self.bias_lock_time = now
            return bias, f"Strong {bias.bias_direction.value} evidence locked."
        if (
            self.locked_bias is not None
            and bias.bias_direction in {BiasDirection.CE, BiasDirection.PE}
            and bias.bias_direction is not self.locked_bias
        ):
            return (
                replace(
                    bias,
                    bias_direction=BiasDirection.CONFLICTED,
                    bias_strength=BiasStrength.WEAK,
                    conflict_factors=bias.conflict_factors
                    + [
                        f"Existing {self.locked_bias.value} bias requires invalidation before flip."
                    ],
                ),
                "Opposite bias blocked pending confirmation/invalidation.",
            )
        return bias, (
            f"{self.locked_bias.value} bias remains locked." if self.locked_bias else None
        )

    def _decay_permission(self, permission: TradePermission, now: datetime) -> BiasDecayStatus:
        if not self.settings.bias_decay_enabled or self.last_permission_time is None:
            return BiasDecayStatus.FRESH
        age_minutes = (now - self.last_permission_time).total_seconds() / 60
        if self.last_permission in {TradePermission.WATCH_CE, TradePermission.WATCH_PE}:
            if age_minutes > self.settings.watch_bias_max_minutes:
                return BiasDecayStatus.EXPIRED
            if age_minutes > self.settings.watch_bias_max_minutes / 2:
                return BiasDecayStatus.AGING
        if (
            self.last_permission in {TradePermission.READY_CE, TradePermission.READY_PE}
            and age_minutes > self.settings.ready_signal_max_minutes
        ):
            return BiasDecayStatus.EXPIRED
        return BiasDecayStatus.FRESH

    def _permission(
        self,
        score: float,
        bias: BiasDirection,
        playbook_permission: PlaybookPermission,
        *,
        hard_blocks: list[str],
        blocks_ready: bool,
    ) -> TradePermission:
        if hard_blocks or playbook_permission in {
            PlaybookPermission.BLOCKED,
            PlaybookPermission.DATA_UNSAFE,
        }:
            return TradePermission.NO_TRADE
        side = (
            TradeSide.CE
            if bias is BiasDirection.CE
            else TradeSide.PE
            if bias is BiasDirection.PE
            else TradeSide.NONE
        )
        if side is TradeSide.NONE:
            return TradePermission.WAIT
        if (
            score >= self.settings.ready_confidence_threshold
            and not blocks_ready
            and playbook_permission is PlaybookPermission.ALLOWED
        ):
            return TradePermission.READY_CE if side is TradeSide.CE else TradePermission.READY_PE
        if score >= self.settings.watch_confidence_threshold:
            return TradePermission.WATCH_CE if side is TradeSide.CE else TradePermission.WATCH_PE
        return TradePermission.WAIT

    @staticmethod
    def _raw_confidence(
        base: float,
        strength: BiasStrength,
        gap_impact: float,
        breadth_impact: float,
        sector_impact: float,
        volatility_impact: float,
        data_quality: float,
    ) -> tuple[float, dict[str, float]]:
        breakdown = {
            "playbook_base": base,
            "bias_strength": (
                12
                if strength is BiasStrength.STRONG
                else 7
                if strength is BiasStrength.MODERATE
                else 2
                if strength is BiasStrength.WEAK
                else 0
            ),
            "gap": gap_impact,
            "breadth": breadth_impact,
            "sector": sector_impact,
            "volatility": volatility_impact,
            "data_quality": (data_quality - 70) * 0.2,
        }
        return round(max(0, min(100, sum(breakdown.values()))), 2), breakdown

    @staticmethod
    def _quality_status(score: float) -> DataQualityStatus:
        return (
            DataQualityStatus.GOOD
            if score >= 85
            else DataQualityStatus.USABLE_WITH_CAUTION
            if score >= 70
            else DataQualityStatus.WEAK
            if score >= 50
            else DataQualityStatus.UNSAFE
        )

    @staticmethod
    def _bank_direction(candles: tuple[CanonicalCandle, ...], primary_trend: str) -> str:
        if len(candles) < 2:
            return "UNAVAILABLE"
        direction = "UP" if candles[-1].close > candles[-2].close else "DOWN"
        return (
            "CONFLICT"
            if (primary_trend == "UP" and direction == "DOWN")
            or (primary_trend == "DOWN" and direction == "UP")
            else direction
        )

    @staticmethod
    def _explanation(
        permission: TradePermission,
        side: TradeSide,
        regime: MarketRegime,
        playbook: str,
        blocks: list[str],
        missing: list[str],
        caps: list[str],
    ) -> str:
        if permission is TradePermission.NO_TRADE:
            return "No trade permission: " + "; ".join(blocks or caps or ["unsafe context"])
        if permission is TradePermission.WAIT:
            return (
                f"Market regime is {regime.value}, but there is no complete directional "
                "playbook. Wait for clearer closed-candle structure."
            )
        if permission in {TradePermission.WATCH_CE, TradePermission.WATCH_PE}:
            return (
                f"Watching {side.value} under {playbook}. "
                f"Still required: {', '.join(missing or caps or ['closed-candle confirmation'])}."
            )
        return (
            f"{side.value} market permission is ready under {playbook}. "
            "Module 2 must still confirm premium response, entry, risk, SL, and target."
        )
