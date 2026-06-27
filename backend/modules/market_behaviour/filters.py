"""Data, breadth, sector, event, expiry, trap, no-chase, and confidence filters."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import date, datetime
from zoneinfo import ZoneInfo

from app.settings import Settings
from backend.contracts.backtesting import CanonicalCandle
from backend.contracts.market_behaviour import ConfidenceGrade, MarketRegime
from backend.contracts.market_context import (
    BreadthDirection,
    EventRiskLevel,
    ManualBreadthInput,
    ManualSectorInput,
    ThetaRiskLevel,
    TrapRiskLevel,
    TrapType,
)
from backend.modules.market_behaviour.session_context import (
    GapContext,
    OpeningRangeContext,
)
from backend.modules.market_behaviour.structure import (
    KeyLevelContext,
    VolatilityContext,
)


@dataclass(frozen=True)
class DataGateOutput:
    data_usable: bool
    data_safe_for_ready: bool
    data_safe_for_watch: bool
    data_quality_score: float
    blocked: bool
    block_reasons: list[str]
    cap_reasons: list[str]
    warnings: list[str]

    def dump(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True)
class BreadthContext:
    breadth_available: bool
    advancing_count: int
    declining_count: int
    unchanged_count: int
    advance_decline_ratio: float | None
    weighted_breadth_score: float
    breadth_direction: str
    breadth_strength: str
    breadth_confirms_ce: bool
    breadth_confirms_pe: bool
    breadth_conflict: bool
    confidence_impact: float
    warnings: list[str]

    def dump(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True)
class SectorLeadershipContext:
    leadership_available: bool
    leading_sectors: list[str]
    lagging_sectors: list[str]
    sector_alignment_score: float
    financials_confirming: bool | None
    banknifty_confirming: bool | None
    sector_confirms_ce: bool
    sector_confirms_pe: bool
    sector_conflict: bool
    confidence_impact: float
    warnings: list[str]

    def dump(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True)
class EventRiskContext:
    event_risk_level: str
    event_name: str | None
    confidence_cap: float
    blocks_ready: bool
    blocks_all_trades: bool
    reason_summary: list[str]
    warnings: list[str]

    def dump(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True)
class ExpiryThetaContext:
    is_expiry_day: bool
    days_to_expiry: int | None
    theta_risk_level: str
    premium_decay_risk: str
    late_day_decay_risk: bool
    option_liquidity_risk: str
    confidence_cap: float
    blocks_ready: bool
    reason_summary: list[str]

    def dump(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True)
class TrapContext:
    trap_type: str
    trap_risk_level: str
    trap_detected: bool
    trap_direction: str
    failed_level: float | None
    confidence_cap: float
    blocks_ready: bool
    blocks_all_trades: bool
    reason_summary: list[str]

    def dump(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True)
class NoChaseContext:
    no_chase_triggered: bool
    move_from_base_points: float
    move_from_base_percent: float
    candles_since_base: int
    distance_from_vwap: float | None
    distance_from_key_level: float | None
    distance_from_or_level: float | None
    recent_impulse_size: float
    pullback_required: bool
    confidence_cap: float
    blocks_ready: bool
    reason_summary: list[str]

    def dump(self) -> dict[str, object]:
        return asdict(self)


class MarketBehaviourDataGate:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def evaluate(
        self,
        *,
        futures_candles: tuple[CanonicalCandle, ...],
        data_quality_score: float,
        candle_quality_summary: list[str],
        freshness_status: str,
        backlog_state: str,
        source_mode: str,
        backtest_reliability_score: float | None,
    ) -> DataGateOutput:
        blocks: list[str] = []
        caps: list[str] = []
        warnings: list[str] = []
        if not futures_candles:
            blocks.append("Nifty futures candles are unavailable.")
        if backlog_state in {"CRITICAL_BACKLOG", "DATA_UNSAFE"}:
            blocks.append("Market-data backlog is critical.")
        if freshness_status in {
            "LIVE_STALE_UNEXPECTED",
            "DATA_UNSAFE",
            "WEBSOCKET_DISCONNECTED",
            "EXCHANGE_TIMESTAMP_INVALID",
        }:
            blocks.append("Primary market data is stale or unsafe.")
        if data_quality_score < self.settings.minimum_market_data_quality_for_watch:
            blocks.append("Market-data quality is below the watch threshold.")
        elif data_quality_score < self.settings.minimum_market_data_quality_for_ready:
            caps.append("Data quality is below the READY threshold.")
        low_quality = any(
            quality not in {"VALID", "GOOD", "COMPLETE"} for quality in candle_quality_summary
        )
        if low_quality:
            caps.append("Recent candle quality is below the READY standard.")
        replay_source = source_mode in {"FAKE_REPLAY", "REPLAY"}
        if replay_source:
            warnings.append("Replay source is not live market data.")
            caps.append("Replay context cannot produce live READY permission.")
        if backtest_reliability_score is not None and backtest_reliability_score < 70:
            caps.append("Backtest reliability is low.")
        blocked = bool(blocks)
        return DataGateOutput(
            data_usable=not blocked,
            data_safe_for_ready=not blocked
            and not replay_source
            and not low_quality
            and data_quality_score >= self.settings.minimum_market_data_quality_for_ready,
            data_safe_for_watch=not blocked,
            data_quality_score=data_quality_score,
            blocked=blocked,
            block_reasons=blocks,
            cap_reasons=caps,
            warnings=warnings,
        )


class WeightedBreadthEngine:
    def evaluate(self, value: ManualBreadthInput | None) -> BreadthContext:
        if value is None:
            return BreadthContext(
                False,
                0,
                0,
                0,
                None,
                0,
                BreadthDirection.UNAVAILABLE.value,
                "UNAVAILABLE",
                False,
                False,
                False,
                -5,
                ["Breadth data is unavailable; no external source was invented."],
            )
        total_directional = value.advancing_count + value.declining_count
        ratio = (
            value.advancing_count / value.declining_count
            if value.declining_count
            else float(value.advancing_count)
        )
        score = value.weighted_breadth_score
        if score is None:
            score = (
                (value.advancing_count - value.declining_count) / max(1, total_directional) * 100
            )
        direction = (
            BreadthDirection.POSITIVE
            if score >= 20
            else BreadthDirection.NEGATIVE
            if score <= -20
            else BreadthDirection.MIXED
        )
        return BreadthContext(
            breadth_available=True,
            advancing_count=value.advancing_count,
            declining_count=value.declining_count,
            unchanged_count=value.unchanged_count,
            advance_decline_ratio=round(ratio, 3),
            weighted_breadth_score=round(score, 2),
            breadth_direction=direction.value,
            breadth_strength=(
                "STRONG" if abs(score) >= 50 else "MODERATE" if abs(score) >= 20 else "WEAK"
            ),
            breadth_confirms_ce=direction is BreadthDirection.POSITIVE,
            breadth_confirms_pe=direction is BreadthDirection.NEGATIVE,
            breadth_conflict=direction is BreadthDirection.MIXED,
            confidence_impact=10 if abs(score) >= 20 else -5,
            warnings=[],
        )


class SectorLeadershipEngine:
    def evaluate(
        self,
        value: ManualSectorInput | None,
        *,
        primary_direction: str,
        banknifty_direction: str,
    ) -> SectorLeadershipContext:
        if value is None:
            conflict = banknifty_direction == "CONFLICT"
            return SectorLeadershipContext(
                False,
                [],
                [],
                0,
                None,
                None,
                False,
                False,
                conflict,
                -10 if conflict else -5,
                ["Sector leadership is unavailable; no subscriptions were added."],
            )
        score = value.sector_alignment_score or 0
        ce = score >= 20
        pe = score <= -20
        conflict = (
            primary_direction == "CE"
            and pe
            or primary_direction == "PE"
            and ce
            or banknifty_direction == "CONFLICT"
            or value.banknifty_confirming is False
        )
        return SectorLeadershipContext(
            leadership_available=True,
            leading_sectors=value.leading_sectors,
            lagging_sectors=value.lagging_sectors,
            sector_alignment_score=score,
            financials_confirming=value.financials_confirming,
            banknifty_confirming=value.banknifty_confirming,
            sector_confirms_ce=ce,
            sector_confirms_pe=pe,
            sector_conflict=conflict,
            confidence_impact=-10 if conflict else 8 if ce or pe else 0,
            warnings=(
                ["Sector leadership conflicts with the primary direction."] if conflict else []
            ),
        )


class EventRiskFilter:
    def evaluate(self, level: EventRiskLevel, name: str | None) -> EventRiskContext:
        caps = {
            EventRiskLevel.NONE: 100,
            EventRiskLevel.LOW: 90,
            EventRiskLevel.MEDIUM: 70,
            EventRiskLevel.HIGH: 60,
            EventRiskLevel.EXTREME: 0,
            EventRiskLevel.UNKNOWN: 75,
        }
        return EventRiskContext(
            event_risk_level=level.value,
            event_name=name,
            confidence_cap=caps[level],
            blocks_ready=level in {EventRiskLevel.HIGH, EventRiskLevel.EXTREME},
            blocks_all_trades=level is EventRiskLevel.EXTREME,
            reason_summary=[
                "No configured event risk."
                if level is EventRiskLevel.NONE
                else f"Manual event risk is {level.value}."
            ],
            warnings=(
                ["Event calendar status is unknown."] if level is EventRiskLevel.UNKNOWN else []
            ),
        )


class ExpiryThetaContextEngine:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def evaluate(self, evaluation_time: datetime, expiry: date | None) -> ExpiryThetaContext:
        expiry_date = expiry
        market_time = evaluation_time.astimezone(ZoneInfo("Asia/Kolkata"))
        days = (expiry_date - market_time.date()).days if expiry_date else None
        is_expiry = days == 0
        late = is_expiry and market_time.hour >= 14
        risk = (
            ThetaRiskLevel.EXTREME
            if late
            else ThetaRiskLevel.HIGH
            if is_expiry
            else ThetaRiskLevel.MEDIUM
            if days is not None and days <= 1
            else ThetaRiskLevel.LOW
            if days is not None
            else ThetaRiskLevel.UNKNOWN
        )
        cap = (
            self.settings.late_expiry_day_confidence_cap
            if late
            else self.settings.expiry_day_confidence_cap
            if is_expiry
            else 75
            if risk is ThetaRiskLevel.UNKNOWN
            else 100
        )
        return ExpiryThetaContext(
            is_expiry_day=is_expiry,
            days_to_expiry=days,
            theta_risk_level=risk.value,
            premium_decay_risk="HIGH" if is_expiry else "NORMAL",
            late_day_decay_risk=late,
            option_liquidity_risk="UNKNOWN" if expiry_date is None else "NORMAL",
            confidence_cap=cap,
            blocks_ready=late,
            reason_summary=[
                "Late expiry-day option buying is capped."
                if late
                else "Expiry-day confirmation is stricter."
                if is_expiry
                else "Selected option expiry is unknown."
                if expiry_date is None
                else f"{days} day(s) to expiry."
            ],
        )


class TrapDetectionEngine:
    def evaluate(
        self,
        candles: tuple[CanonicalCandle, ...],
        opening_range: OpeningRangeContext,
        gap: GapContext,
    ) -> TrapContext:
        if not candles:
            return TrapContext(
                TrapType.UNKNOWN.value,
                TrapRiskLevel.MEDIUM.value,
                False,
                "NONE",
                None,
                60,
                True,
                False,
                ["Trap state is unavailable."],
            )
        latest = candles[-1]
        bull_trap = (
            opening_range.or_high is not None
            and latest.high > opening_range.or_high
            and latest.close <= opening_range.or_high
        )
        bear_trap = (
            opening_range.or_low is not None
            and latest.low < opening_range.or_low
            and latest.close >= opening_range.or_low
        )
        gap_trap = gap.trapped_gap_risk
        detected = bull_trap or bear_trap or gap_trap
        trap_type = (
            TrapType.BULL_TRAP
            if bull_trap
            else TrapType.BEAR_TRAP
            if bear_trap
            else TrapType.GAP_TRAP
            if gap_trap
            else TrapType.NO_TRAP
        )
        risk = TrapRiskLevel.HIGH if detected else TrapRiskLevel.NONE
        return TrapContext(
            trap_type=trap_type.value,
            trap_risk_level=risk.value,
            trap_detected=detected,
            trap_direction="DOWN" if bull_trap else "UP" if bear_trap else "NONE",
            failed_level=(
                opening_range.or_high if bull_trap else opening_range.or_low if bear_trap else None
            ),
            confidence_cap=50 if detected else 100,
            blocks_ready=detected,
            blocks_all_trades=False,
            reason_summary=[
                f"{trap_type.value} detected from closed-candle rejection."
                if detected
                else "No closed-candle trap is detected."
            ],
        )


class NoChaseEngine:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def evaluate(
        self,
        candles: tuple[CanonicalCandle, ...],
        levels: KeyLevelContext,
        opening_range: OpeningRangeContext,
        *,
        vwap: float | None,
    ) -> NoChaseContext:
        if len(candles) < 2:
            return NoChaseContext(
                False,
                0,
                0,
                0,
                None,
                None,
                None,
                0,
                False,
                100,
                False,
                ["Insufficient candles for no-chase analysis."],
            )
        sample = candles[-self.settings.max_impulse_candles_without_pullback :]
        base = sample[0].open
        latest = sample[-1].close
        points = latest - base
        percent = abs(points) / base * 100 if base else 0
        same_direction = all((item.close > item.open) == (points > 0) for item in sample)
        triggered = (
            same_direction
            and len(sample) >= self.settings.max_impulse_candles_without_pullback
            and (percent >= 0.6 or levels.chase_distance_warning)
        )
        key_level = levels.nearest_support if points > 0 else levels.nearest_resistance
        return NoChaseContext(
            no_chase_triggered=triggered,
            move_from_base_points=round(points, 2),
            move_from_base_percent=round(percent, 3),
            candles_since_base=len(sample),
            distance_from_vwap=(round(abs(latest - vwap) / latest * 100, 3) if vwap else None),
            distance_from_key_level=(
                round(abs(latest - key_level) / latest * 100, 3) if key_level else None
            ),
            distance_from_or_level=(
                round(
                    abs(latest - (opening_range.or_high if points > 0 else opening_range.or_low))
                    / latest
                    * 100,
                    3,
                )
                if (opening_range.or_high is not None and opening_range.or_low is not None)
                else None
            ),
            recent_impulse_size=round(abs(points), 2),
            pullback_required=triggered,
            confidence_cap=60 if triggered else 100,
            blocks_ready=triggered,
            reason_summary=[
                "Move is extended; wait for a pullback/retest."
                if triggered
                else "Move is not overextended."
            ],
        )


class ConfidenceCapEngine:
    def apply(
        self,
        raw_score: float,
        *,
        regime: MarketRegime,
        session_phase: str,
        data_gate: DataGateOutput,
        event: EventRiskContext,
        expiry: ExpiryThetaContext,
        trap: TrapContext,
        no_chase: NoChaseContext,
        breadth: BreadthContext,
        sectors: SectorLeadershipContext,
        volatility: VolatilityContext,
        directional_level_conflict: bool,
        playbook_cap: float,
        settings: Settings,
    ) -> tuple[float, float, list[str]]:
        caps: list[tuple[float, str]] = [(playbook_cap, "Active playbook cap.")]
        if data_gate.blocked:
            caps.append((0, "Data gate blocked."))
        elif data_gate.cap_reasons:
            caps.append((70, " ".join(data_gate.cap_reasons)))
        if regime is MarketRegime.CHOP:
            caps.append((45, "Choppy regime."))
        if regime is MarketRegime.RANGE:
            caps.append((50, "Range regime."))
        if session_phase in {"OPENING_VOLATILITY", "OPENING_RANGE_FORMATION"}:
            caps.append((settings.opening_volatility_confidence_cap, "Opening volatility."))
        if session_phase == "CLOSING_VOLATILITY":
            caps.append((settings.closing_volatility_confidence_cap, "Closing volatility."))
        caps.extend(
            [
                (event.confidence_cap, f"Event risk: {event.event_risk_level}."),
                (expiry.confidence_cap, f"Theta risk: {expiry.theta_risk_level}."),
                (trap.confidence_cap, f"Trap risk: {trap.trap_risk_level}."),
                (no_chase.confidence_cap, "No-chase rule."),
            ]
        )
        if breadth.breadth_direction in {"MIXED", "UNAVAILABLE"}:
            caps.append((settings.weak_breadth_confidence_cap, "Breadth is weak/unavailable."))
        if sectors.sector_conflict:
            caps.append((settings.sector_conflict_confidence_cap, "Sector conflict."))
        if directional_level_conflict:
            caps.append((70, "Preferred side is directly into a nearby key level."))
        if volatility.volatility_regime in {"EXTREME", "CHOPPY_VOLATILE"}:
            caps.append((50, "Erratic volatility."))
        cap, _ = min(caps, key=lambda item: item[0])
        reasons = [reason for value, reason in caps if value == cap or value < raw_score]
        return min(raw_score, cap), cap, list(dict.fromkeys(reasons))

    @staticmethod
    def grade(score: float, blocked: bool) -> ConfidenceGrade:
        if blocked or score < 40:
            return ConfidenceGrade.NO_TRADE
        if score >= 90:
            return ConfidenceGrade.A_PLUS
        if score >= 80:
            return ConfidenceGrade.A
        if score >= 70:
            return ConfidenceGrade.B
        if score >= 60:
            return ConfidenceGrade.C
        return ConfidenceGrade.D
