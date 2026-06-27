"""Session, pre-market gap, and opening-range analysis."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, time
from zoneinfo import ZoneInfo

from app.settings import Settings
from backend.contracts.backtesting import CanonicalCandle
from backend.contracts.market_context import GapType, SessionPhase

IST = ZoneInfo("Asia/Kolkata")


@dataclass(frozen=True)
class GapContext:
    gap_type: str
    gap_size_points: float
    gap_size_percent: float
    gap_direction: str
    gap_accepted: bool
    gap_rejected: bool
    gap_fill_started: bool
    gap_fill_completed: bool
    trapped_gap_risk: bool
    continuation_probability_score: float
    reversal_probability_score: float
    confidence_impact: float
    reason_summary: list[str]

    def dump(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True)
class OpeningRangeContext:
    or_start_time: datetime | None
    or_end_time: datetime | None
    or_high: float | None
    or_low: float | None
    or_mid: float | None
    or_range_points: float
    or_range_percent: float
    range_quality: str
    breakout_direction: str
    breakout_confirmed: bool
    breakdown_confirmed: bool
    false_breakout_risk: bool
    retest_status: str
    inside_range: bool
    outside_range: bool
    complete: bool
    reason_summary: list[str]

    def dump(self) -> dict[str, object]:
        return asdict(self)


class MarketSessionPhaseEngine:
    def classify(self, timestamp: datetime) -> SessionPhase:
        local = timestamp.astimezone(IST)
        if local.weekday() >= 5:
            return SessionPhase.WEEKEND
        current = local.time()
        if current < time(9, 15):
            return SessionPhase.PRE_MARKET
        if current < time(9, 20):
            return SessionPhase.OPENING_VOLATILITY
        if current < time(9, 30):
            return SessionPhase.OPENING_RANGE_FORMATION
        if current < time(10, 15):
            return SessionPhase.POST_OPEN_CONFIRMATION
        if current < time(13, 30):
            return SessionPhase.MIDDAY
        if current < time(14, 45):
            return SessionPhase.AFTERNOON_TREND
        if current <= time(15, 30):
            return SessionPhase.CLOSING_VOLATILITY
        return SessionPhase.MARKET_CLOSED


class GapBehaviourEngine:
    def evaluate(
        self,
        candles: tuple[CanonicalCandle, ...],
        *,
        previous_close: float | None,
        previous_high: float | None,
        previous_low: float | None,
    ) -> GapContext:
        if not candles or previous_close is None:
            return GapContext(
                GapType.UNKNOWN.value,
                0,
                0,
                "UNKNOWN",
                False,
                False,
                False,
                False,
                False,
                0,
                0,
                -5,
                ["Previous close or opening candle is unavailable."],
            )
        opening = candles[0].open
        points = opening - previous_close
        percent = points / previous_close * 100 if previous_close else 0
        big = abs(percent) >= 0.5
        if abs(percent) < 0.1:
            gap_type = GapType.FLAT_OPEN
        elif points > 0 and previous_high is not None and opening > previous_high:
            gap_type = GapType.GAP_UP_ABOVE_RESISTANCE
        elif points < 0 and previous_low is not None and opening < previous_low:
            gap_type = GapType.GAP_DOWN_BELOW_SUPPORT
        elif points > 0:
            gap_type = GapType.BIG_GAP_UP if big else GapType.SMALL_GAP_UP
        else:
            gap_type = GapType.BIG_GAP_DOWN if big else GapType.SMALL_GAP_DOWN
        latest = candles[-1]
        accepted = (points > 0 and latest.close >= opening) or (
            points < 0 and latest.close <= opening
        )
        rejected = (points > 0 and latest.close < opening) or (
            points < 0 and latest.close > opening
        )
        fill_started = (points > 0 and latest.low < opening) or (
            points < 0 and latest.high > opening
        )
        fill_completed = (points > 0 and latest.low <= previous_close) or (
            points < 0 and latest.high >= previous_close
        )
        trap = rejected and abs(percent) >= 0.25
        return GapContext(
            gap_type=gap_type.value,
            gap_size_points=round(points, 2),
            gap_size_percent=round(percent, 3),
            gap_direction="UP" if points > 0 else "DOWN" if points < 0 else "FLAT",
            gap_accepted=accepted,
            gap_rejected=rejected,
            gap_fill_started=fill_started,
            gap_fill_completed=fill_completed,
            trapped_gap_risk=trap,
            continuation_probability_score=70 if accepted else 30,
            reversal_probability_score=70 if rejected else 30,
            confidence_impact=10 if accepted else -15 if trap else 0,
            reason_summary=[
                f"{gap_type.value}: open {opening:.2f} versus prior close {previous_close:.2f}.",
                "Gap is accepted." if accepted else "Gap lacks acceptance.",
            ],
        )


class OpeningRangeEngine:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def evaluate(
        self,
        candles: tuple[CanonicalCandle, ...],
        evaluation_time: datetime,
    ) -> OpeningRangeContext:
        if not candles:
            return OpeningRangeContext(
                None,
                None,
                None,
                None,
                None,
                0,
                0,
                "UNAVAILABLE",
                "NONE",
                False,
                False,
                False,
                "UNAVAILABLE",
                False,
                False,
                False,
                ["Opening range candles are unavailable."],
            )
        local_date = evaluation_time.astimezone(IST).date()
        start = datetime.combine(local_date, time(9, 15), tzinfo=IST)
        end = start.replace(
            hour=(start.hour + (start.minute + self.settings.opening_range_minutes) // 60),
            minute=(start.minute + self.settings.opening_range_minutes) % 60,
        )
        range_candles = [
            candle for candle in candles if start <= candle.timestamp.astimezone(IST) < end
        ]
        complete = evaluation_time.astimezone(IST) >= end
        if not range_candles:
            return OpeningRangeContext(
                start,
                end,
                None,
                None,
                None,
                0,
                0,
                "UNAVAILABLE",
                "NONE",
                False,
                False,
                False,
                "UNAVAILABLE",
                False,
                False,
                complete,
                ["No candles fall inside the configured opening range."],
            )
        high = max(item.high for item in range_candles)
        low = min(item.low for item in range_candles)
        mid = (high + low) / 2
        latest = candles[-1]
        breakout = complete and latest.close > high
        breakdown = complete and latest.close < low
        false_breakout = complete and (
            (latest.high > high and latest.close <= high)
            or (latest.low < low and latest.close >= low)
        )
        inside = low <= latest.close <= high
        outside = not inside
        retest = (
            "OR_HIGH_RETEST"
            if breakout and latest.low <= high
            else "OR_LOW_RETEST"
            if breakdown and latest.high >= low
            else "NOT_CONFIRMED"
        )
        range_points = high - low
        return OpeningRangeContext(
            or_start_time=start,
            or_end_time=end,
            or_high=high,
            or_low=low,
            or_mid=mid,
            or_range_points=round(range_points, 2),
            or_range_percent=round(range_points / mid * 100, 3) if mid else 0,
            range_quality=(
                "NARROW"
                if range_points / mid * 100 < 0.25
                else "WIDE"
                if range_points / mid * 100 > 1
                else "NORMAL"
            ),
            breakout_direction="UP" if breakout else "DOWN" if breakdown else "NONE",
            breakout_confirmed=breakout,
            breakdown_confirmed=breakdown,
            false_breakout_risk=false_breakout,
            retest_status=retest,
            inside_range=inside,
            outside_range=outside,
            complete=complete,
            reason_summary=[
                "Opening range complete." if complete else "Opening range is still forming.",
                "Close confirmed above OR high."
                if breakout
                else "Close confirmed below OR low."
                if breakdown
                else "No confirmed opening-range break.",
            ],
        )
