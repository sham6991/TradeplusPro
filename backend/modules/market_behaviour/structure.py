"""Key levels, trend structure, volatility, regime, bias, and playbooks."""

from __future__ import annotations

from dataclasses import asdict, dataclass

from backend.contracts.backtesting import CanonicalCandle
from backend.contracts.market_behaviour import (
    BiasDirection,
    BiasStrength,
    MarketRegime,
    MarketSubRegime,
)
from backend.contracts.market_context import TrendDirection, VolatilityRegime
from backend.contracts.playbooks import (
    ActivePlaybook,
    PlaybookContext,
    PlaybookPermission,
)
from backend.core.enums import TradeSide
from backend.modules.market_behaviour.session_context import (
    GapContext,
    OpeningRangeContext,
)


@dataclass(frozen=True)
class KeyLevelContext:
    nearest_support: float | None
    nearest_resistance: float | None
    price_above_vwap: bool | None
    price_below_vwap: bool | None
    breakout_level: float | None
    breakdown_level: float | None
    level_reaction: str
    level_congestion: bool
    level_distance_ok: bool
    chase_distance_warning: bool
    reason_summary: list[str]

    def dump(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True)
class TrendStructureContext:
    short_term_trend: str
    medium_term_trend: str
    higher_highs: bool
    higher_lows: bool
    lower_highs: bool
    lower_lows: bool
    trend_slope: float
    trend_strength: float
    trend_consistency: float
    pullback_status: str
    impulse_status: str
    compression_status: str
    expansion_status: str
    structure_break_direction: str
    structure_break_confirmed: bool
    reason_summary: list[str]

    def dump(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True)
class VolatilityContext:
    volatility_regime: str
    recent_range_expansion: bool
    recent_range_compression: bool
    atr_available: bool
    atr_value: float | None
    opening_range_volatility: float
    wickiness_score: float
    trend_smoothness_score: float
    volatility_confidence_impact: float
    warnings: list[str]

    def dump(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True)
class BiasContext:
    bias_direction: BiasDirection
    bias_strength: BiasStrength
    bias_score: float
    ce_factors: list[str]
    pe_factors: list[str]
    neutral_factors: list[str]
    conflict_factors: list[str]
    reason_summary: list[str]

    def dump(self) -> dict[str, object]:
        return asdict(self)


class KeyLevelEngine:
    def evaluate(
        self,
        candles: tuple[CanonicalCandle, ...],
        opening_range: OpeningRangeContext,
        *,
        previous_high: float | None,
        previous_low: float | None,
        previous_close: float | None,
        vwap: float | None,
        manual_levels: tuple[float, ...] = (),
    ) -> KeyLevelContext:
        if not candles:
            return KeyLevelContext(
                None,
                None,
                None,
                None,
                None,
                None,
                "UNAVAILABLE",
                False,
                False,
                False,
                ["Current price is unavailable."],
            )
        price = candles[-1].close
        levels = [
            value
            for value in (
                previous_high,
                previous_low,
                previous_close,
                opening_range.or_high,
                opening_range.or_low,
                vwap,
                *manual_levels,
            )
            if value is not None
        ]
        supports = [value for value in levels if value <= price]
        resistance = [value for value in levels if value > price]
        nearest_support = max(supports, default=None)
        nearest_resistance = min(resistance, default=None)
        distances = sorted(abs(price - value) / price * 100 for value in levels)
        congestion = len([value for value in distances if value <= 0.15]) >= 2
        nearest_distance = min(distances, default=100)
        chase = nearest_distance > 0.8
        return KeyLevelContext(
            nearest_support=nearest_support,
            nearest_resistance=nearest_resistance,
            price_above_vwap=price > vwap if vwap is not None else None,
            price_below_vwap=price < vwap if vwap is not None else None,
            breakout_level=opening_range.or_high,
            breakdown_level=opening_range.or_low,
            level_reaction=(
                "HOLDING_ABOVE_BREAKOUT"
                if opening_range.breakout_confirmed
                else "HOLDING_BELOW_BREAKDOWN"
                if opening_range.breakdown_confirmed
                else "INSIDE_LEVEL_STRUCTURE"
            ),
            level_congestion=congestion,
            level_distance_ok=not chase,
            chase_distance_warning=chase,
            reason_summary=[
                f"Nearest support: {nearest_support}.",
                f"Nearest resistance: {nearest_resistance}.",
                "Price is extended from known levels."
                if chase
                else "Price remains reasonably close to known structure.",
            ],
        )


class TrendStructureEngine:
    def evaluate(self, candles: tuple[CanonicalCandle, ...]) -> TrendStructureContext:
        if not candles:
            return TrendStructureContext(
                TrendDirection.UNKNOWN.value,
                TrendDirection.UNKNOWN.value,
                False,
                False,
                False,
                False,
                0,
                0,
                0,
                "UNKNOWN",
                "UNKNOWN",
                "UNKNOWN",
                "UNKNOWN",
                "NONE",
                False,
                ["At least three closed candles are required."],
            )
        closed = tuple(candle for candle in candles if candle.timestamp <= candles[-1].timestamp)
        if len(closed) < 3:
            return TrendStructureContext(
                TrendDirection.UNKNOWN.value,
                TrendDirection.UNKNOWN.value,
                False,
                False,
                False,
                False,
                0,
                0,
                0,
                "UNKNOWN",
                "UNKNOWN",
                "UNKNOWN",
                "UNKNOWN",
                "NONE",
                False,
                ["At least three closed candles are required."],
            )
        sample = closed[-6:]
        higher_highs = all(
            current.high > previous.high
            for previous, current in zip(sample, sample[1:], strict=False)
        )
        higher_lows = all(
            current.low > previous.low
            for previous, current in zip(sample, sample[1:], strict=False)
        )
        lower_highs = all(
            current.high < previous.high
            for previous, current in zip(sample, sample[1:], strict=False)
        )
        lower_lows = all(
            current.low < previous.low
            for previous, current in zip(sample, sample[1:], strict=False)
        )
        slope = (sample[-1].close - sample[0].close) / max(1, len(sample) - 1)
        directions = [
            1 if current.close > previous.close else -1 if current.close < previous.close else 0
            for previous, current in zip(sample, sample[1:], strict=False)
        ]
        dominant = abs(sum(directions)) / max(1, len(directions)) * 100
        if higher_highs and higher_lows:
            direction = TrendDirection.UP
        elif lower_highs and lower_lows:
            direction = TrendDirection.DOWN
        elif max(item.high for item in sample) - min(item.low for item in sample) < (
            sum(item.close for item in sample) / len(sample) * 0.004
        ):
            direction = TrendDirection.SIDEWAYS
        else:
            direction = TrendDirection.MIXED
        ranges = [item.high - item.low for item in sample]
        compression = ranges[-1] < sum(ranges[:-1]) / max(1, len(ranges) - 1) * 0.6
        expansion = ranges[-1] > sum(ranges[:-1]) / max(1, len(ranges) - 1) * 1.5
        return TrendStructureContext(
            short_term_trend=direction.value,
            medium_term_trend=direction.value if dominant >= 60 else TrendDirection.MIXED.value,
            higher_highs=higher_highs,
            higher_lows=higher_lows,
            lower_highs=lower_highs,
            lower_lows=lower_lows,
            trend_slope=round(slope, 4),
            trend_strength=round(dominant, 2),
            trend_consistency=round(dominant, 2),
            pullback_status="CONTROLLED_PULLBACK" if 40 <= dominant < 100 else "NONE",
            impulse_status="STRONG" if abs(slope) > sample[-1].close * 0.001 else "NORMAL",
            compression_status="COMPRESSED" if compression else "NORMAL",
            expansion_status="EXPANDING" if expansion else "NORMAL",
            structure_break_direction=("UP" if higher_highs else "DOWN" if lower_lows else "NONE"),
            structure_break_confirmed=higher_highs and higher_lows or lower_highs and lower_lows,
            reason_summary=[
                f"Closed-candle structure is {direction.value}.",
                f"Trend consistency is {dominant:.1f}%.",
            ],
        )


class VolatilityContextEngine:
    def evaluate(
        self,
        candles: tuple[CanonicalCandle, ...],
        opening_range: OpeningRangeContext,
    ) -> VolatilityContext:
        if len(candles) < 3:
            return VolatilityContext(
                VolatilityRegime.UNKNOWN.value,
                False,
                False,
                False,
                None,
                0,
                0,
                0,
                -5,
                ["Insufficient candles for volatility context."],
            )
        sample = candles[-6:]
        ranges = [item.high - item.low for item in sample]
        atr = sum(ranges) / len(ranges)
        latest_range = ranges[-1]
        expansion = latest_range > atr * 1.5
        compression = latest_range < atr * 0.6
        wickiness = (
            sum(
                max(0, (item.high - item.low) - abs(item.close - item.open))
                / max(item.high - item.low, 1e-9)
                for item in sample
            )
            / len(sample)
            * 100
        )
        smoothness = max(0, 100 - wickiness)
        if wickiness > 65 and latest_range > atr:
            regime = VolatilityRegime.CHOPPY_VOLATILE
        elif latest_range > atr * 2.5:
            regime = VolatilityRegime.EXTREME
        elif expansion:
            regime = VolatilityRegime.HIGH_EXPANSION
        elif compression:
            regime = VolatilityRegime.LOW_COMPRESSION
        else:
            regime = VolatilityRegime.NORMAL
        return VolatilityContext(
            volatility_regime=regime.value,
            recent_range_expansion=expansion,
            recent_range_compression=compression,
            atr_available=True,
            atr_value=round(atr, 3),
            opening_range_volatility=opening_range.or_range_percent,
            wickiness_score=round(wickiness, 2),
            trend_smoothness_score=round(smoothness, 2),
            volatility_confidence_impact=(
                -20
                if regime in {VolatilityRegime.EXTREME, VolatilityRegime.CHOPPY_VOLATILE}
                else 8
                if regime is VolatilityRegime.HIGH_EXPANSION and smoothness > 60
                else 0
            ),
            warnings=["High wickiness reduces confidence."] if wickiness > 60 else [],
        )


class MarketRegimeClassifier:
    def classify(
        self,
        trend: TrendStructureContext,
        opening_range: OpeningRangeContext,
        gap: GapContext,
        volatility: VolatilityContext,
        *,
        trap_detected: bool,
    ) -> tuple[MarketRegime, MarketSubRegime]:
        if trap_detected:
            return MarketRegime.TRAP, MarketSubRegime.LIQUIDITY_SWEEP
        if opening_range.breakout_confirmed:
            return MarketRegime.BREAKOUT, MarketSubRegime.OR_BREAKOUT
        if opening_range.breakdown_confirmed:
            return MarketRegime.BREAKDOWN, MarketSubRegime.OR_BREAKDOWN
        if gap.gap_accepted and gap.gap_direction != "FLAT":
            return MarketRegime.GAP_AND_GO, MarketSubRegime.CLEAN_TREND
        if gap.gap_rejected and gap.gap_direction != "FLAT":
            return MarketRegime.GAP_FADE, MarketSubRegime.WEAK_TREND
        if trend.compression_status == "COMPRESSED":
            return MarketRegime.COMPRESSION, MarketSubRegime.RANGE_CENTER
        if volatility.volatility_regime == VolatilityRegime.CHOPPY_VOLATILE.value:
            return MarketRegime.CHOP, MarketSubRegime.RANGE_CENTER
        if trend.short_term_trend == TrendDirection.UP.value:
            return MarketRegime.TREND_UP, MarketSubRegime.CLEAN_TREND
        if trend.short_term_trend == TrendDirection.DOWN.value:
            return MarketRegime.TREND_DOWN, MarketSubRegime.CLEAN_TREND
        if trend.short_term_trend == TrendDirection.SIDEWAYS.value:
            return MarketRegime.RANGE, MarketSubRegime.RANGE_CENTER
        return MarketRegime.UNKNOWN, MarketSubRegime.WEAK_TREND


class MarketBiasEngine:
    def evaluate(
        self,
        regime: MarketRegime,
        trend: TrendStructureContext,
        levels: KeyLevelContext,
        gap: GapContext,
        *,
        breadth_direction: str,
        sector_score: float | None,
        banknifty_direction: str,
    ) -> BiasContext:
        ce: list[str] = []
        pe: list[str] = []
        neutral: list[str] = []
        conflicts: list[str] = []
        if regime in {MarketRegime.TREND_UP, MarketRegime.BREAKOUT}:
            ce.append(f"Regime is {regime.value}.")
        if regime in {MarketRegime.TREND_DOWN, MarketRegime.BREAKDOWN}:
            pe.append(f"Regime is {regime.value}.")
        if trend.higher_highs and trend.higher_lows:
            ce.append("Higher highs and higher lows are confirmed.")
        if trend.lower_highs and trend.lower_lows:
            pe.append("Lower highs and lower lows are confirmed.")
        if levels.price_above_vwap is True:
            ce.append("Price is above VWAP.")
        if levels.price_below_vwap is True:
            pe.append("Price is below VWAP.")
        if gap.gap_accepted and gap.gap_direction == "UP":
            ce.append("Up gap is accepted.")
        if gap.gap_accepted and gap.gap_direction == "DOWN":
            pe.append("Down gap is accepted.")
        if breadth_direction == "POSITIVE":
            ce.append("Breadth is positive.")
        elif breadth_direction == "NEGATIVE":
            pe.append("Breadth is negative.")
        elif breadth_direction in {"MIXED", "UNAVAILABLE"}:
            neutral.append(f"Breadth is {breadth_direction.lower()}.")
        if sector_score is not None:
            (ce if sector_score > 20 else pe if sector_score < -20 else neutral).append(
                "Sector leadership alignment contributes to bias."
            )
        if banknifty_direction == "CONFLICT":
            conflicts.append("Bank Nifty conflicts with primary direction.")
        ce_score = len(ce) * 18
        pe_score = len(pe) * 18
        if ce_score and pe_score:
            direction = BiasDirection.CONFLICTED
            strength = BiasStrength.WEAK
            score = abs(ce_score - pe_score)
        elif ce_score > pe_score:
            direction = BiasDirection.CE
            score = ce_score
            strength = self._strength(score)
        elif pe_score > ce_score:
            direction = BiasDirection.PE
            score = pe_score
            strength = self._strength(score)
        else:
            direction = BiasDirection.NEUTRAL
            strength = BiasStrength.NONE
            score = 0
        return BiasContext(
            bias_direction=direction,
            bias_strength=strength,
            bias_score=min(100, score),
            ce_factors=ce,
            pe_factors=pe,
            neutral_factors=neutral,
            conflict_factors=conflicts,
            reason_summary=(ce or pe or neutral or ["No directional evidence."]),
        )

    @staticmethod
    def _strength(score: float) -> BiasStrength:
        return (
            BiasStrength.STRONG
            if score >= 65
            else BiasStrength.MODERATE
            if score >= 40
            else BiasStrength.WEAK
        )


class MarketPlaybookClassifier:
    def classify(
        self,
        regime: MarketRegime,
        bias: BiasContext,
        opening_range: OpeningRangeContext,
        *,
        trap_detected: bool,
        event_block: bool,
        data_unsafe: bool,
        no_chase: bool,
    ) -> PlaybookContext:
        if data_unsafe:
            return self._blocked(ActivePlaybook.NO_TRADE_DATA_UNSAFE, "Unsafe data.")
        if event_block:
            return self._blocked(ActivePlaybook.NO_TRADE_EVENT, "Event risk blocks.")
        if trap_detected:
            return self._blocked(ActivePlaybook.NO_TRADE_TRAP, "Trap risk blocks.")
        if regime is MarketRegime.CHOP:
            return self._blocked(ActivePlaybook.NO_TRADE_CHOP, "Choppy market blocks.")
        if opening_range.breakout_confirmed and bias.bias_direction is BiasDirection.CE:
            return self._directional(
                ActivePlaybook.OR_BREAKOUT_CONTINUATION,
                TradeSide.CE,
                no_chase,
                "OR breakout continuation",
            )
        if opening_range.breakdown_confirmed and bias.bias_direction is BiasDirection.PE:
            return self._directional(
                ActivePlaybook.OR_BREAKDOWN_CONTINUATION,
                TradeSide.PE,
                no_chase,
                "OR breakdown continuation",
            )
        if regime is MarketRegime.TREND_UP and bias.bias_direction is BiasDirection.CE:
            return self._directional(
                ActivePlaybook.TREND_PULLBACK_CE,
                TradeSide.CE,
                True,
                "Trend requires controlled pullback confirmation",
            )
        if regime is MarketRegime.TREND_DOWN and bias.bias_direction is BiasDirection.PE:
            return self._directional(
                ActivePlaybook.TREND_PULLBACK_PE,
                TradeSide.PE,
                True,
                "Trend requires controlled pullback confirmation",
            )
        if regime is MarketRegime.COMPRESSION:
            side = TradeSide.CE if bias.bias_direction is BiasDirection.CE else TradeSide.PE
            return self._directional(
                ActivePlaybook.COMPRESSION_BREAKOUT
                if side is TradeSide.CE
                else ActivePlaybook.COMPRESSION_BREAKDOWN,
                side,
                True,
                "Compression requires expansion confirmation",
            )
        return PlaybookContext(
            active_playbook=ActivePlaybook.UNKNOWN,
            playbook_family="NONE",
            side=TradeSide.NONE,
            playbook_quality="UNCONFIRMED",
            required_confirmations=["A recognized market playbook"],
            missing_confirmations=["No supported playbook is active"],
            invalidation_conditions=[],
            confidence_base=40,
            playbook_permission=PlaybookPermission.WATCH_ONLY,
            reason_summary=["Directional evidence has no complete playbook."],
        )

    @staticmethod
    def _blocked(playbook: ActivePlaybook, reason: str) -> PlaybookContext:
        return PlaybookContext(
            active_playbook=playbook,
            playbook_family="NO_TRADE",
            side=TradeSide.NONE,
            playbook_quality="BLOCKED",
            confidence_cap=0,
            playbook_permission=PlaybookPermission.BLOCKED,
            reason_summary=[reason],
        )

    @staticmethod
    def _directional(
        playbook: ActivePlaybook,
        side: TradeSide,
        watch_only: bool,
        reason: str,
    ) -> PlaybookContext:
        missing = ["Retest/pullback confirmation"] if watch_only else []
        return PlaybookContext(
            active_playbook=playbook,
            playbook_family="DIRECTIONAL",
            side=side,
            playbook_quality="WATCH" if watch_only else "CONFIRMED",
            required_confirmations=["Closed candle", "Level hold", "Module 2 premium response"],
            missing_confirmations=missing,
            invalidation_conditions=["Close back through the confirmed structure level"],
            confidence_base=72 if watch_only else 82,
            confidence_cap=70 if watch_only else 100,
            playbook_permission=(
                PlaybookPermission.WATCH_ONLY if watch_only else PlaybookPermission.ALLOWED
            ),
            reason_summary=[reason],
        )
