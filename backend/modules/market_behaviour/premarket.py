"""Conservative previous-session and opening context."""

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class PreMarketContext:
    previous_day_high: float | None
    previous_day_low: float | None
    previous_day_close: float | None
    previous_day_range: float | None
    overnight_gap_points: float | None
    overnight_gap_percent: float | None
    gap_type: str
    initial_bias_hint: str
    premarket_risk_level: str
    context_quality: float
    assumptions: list[str]
    warnings: list[str]

    def dump(self) -> dict[str, object]:
        return asdict(self)


class PreMarketContextEngine:
    def evaluate(
        self,
        *,
        previous_high: float | None,
        previous_low: float | None,
        previous_close: float | None,
        current_open: float | None,
    ) -> PreMarketContext:
        complete = all(
            value is not None
            for value in (previous_high, previous_low, previous_close, current_open)
        )
        previous_range = (
            previous_high - previous_low
            if previous_high is not None and previous_low is not None
            else None
        )
        points = (
            current_open - previous_close
            if current_open is not None and previous_close is not None
            else None
        )
        percent = points / previous_close * 100 if points is not None and previous_close else None
        if percent is None:
            gap_type = "UNKNOWN"
            hint = "NEUTRAL"
        elif abs(percent) < 0.1:
            gap_type = "FLAT_OPEN"
            hint = "NEUTRAL"
        elif percent > 0:
            gap_type = "BIG_GAP_UP" if percent >= 0.5 else "SMALL_GAP_UP"
            hint = "CE_WATCH"
        else:
            gap_type = "BIG_GAP_DOWN" if percent <= -0.5 else "SMALL_GAP_DOWN"
            hint = "PE_WATCH"
        return PreMarketContext(
            previous_day_high=previous_high,
            previous_day_low=previous_low,
            previous_day_close=previous_close,
            previous_day_range=previous_range,
            overnight_gap_points=points,
            overnight_gap_percent=percent,
            gap_type=gap_type,
            initial_bias_hint=hint,
            premarket_risk_level=(
                "HIGH" if percent is not None and abs(percent) >= 0.75 else "NORMAL"
            ),
            context_quality=100 if complete else 50 if previous_close is not None else 0,
            assumptions=["Opening price is the first visible canonical futures candle."],
            warnings=[] if complete else ["Previous-session context is incomplete."],
        )
