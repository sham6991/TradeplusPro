"""No-lookahead violation recorder and blocking guard."""

from datetime import datetime
from uuid import uuid4

from backend.contracts.backtest_reports import (
    NoLookaheadViolation,
    NoLookaheadViolationType,
)


class NoLookaheadGuard:
    def __init__(self) -> None:
        self.violations: list[NoLookaheadViolation] = []

    def assert_visible(
        self,
        *,
        data_timestamp: datetime,
        decision_time: datetime,
        module: str,
        violation_type: NoLookaheadViolationType = (NoLookaheadViolationType.FUTURE_CANDLE_ACCESS),
    ) -> None:
        if data_timestamp <= decision_time:
            return
        violation = NoLookaheadViolation(
            violation_id=f"LOOK_{uuid4().hex[:12]}",
            decision_time=decision_time,
            data_timestamp=data_timestamp,
            module=module,
            severity="CRITICAL",
            violation_type=violation_type,
            message="Future historical data was requested.",
            action_taken="BACKTEST_BLOCKED",
        )
        self.violations.append(violation)
        raise ValueError(violation.message)

    def record_uploaded_indicator_risk(self, decision_time: datetime) -> None:
        self.violations.append(
            NoLookaheadViolation(
                violation_id=f"LOOK_{uuid4().hex[:12]}",
                decision_time=decision_time,
                data_timestamp=decision_time,
                module="indicator_input",
                severity="WARNING",
                violation_type=(NoLookaheadViolationType.UPLOADED_INDICATOR_LOOKAHEAD_RISK),
                message="Uploaded indicator values can contain future-data leakage.",
                action_taken="SAMPLE_INVALIDATED",
            )
        )
