"""Mode-specific safety gates derived from validation reports."""

from backend.contracts.schema import SchemaSafetyGateResult, SchemaValidationReport


class SchemaSafetyGate:
    def evaluate(self, report: SchemaValidationReport) -> list[SchemaSafetyGateResult]:
        reasons = [issue.message for issue in report.errors]
        warnings = [issue.message for issue in report.warnings]
        confirmations = list(report.assumptions)
        return [
            SchemaSafetyGateResult(
                gate_name="BACKTEST_PREPARATION",
                allowed=report.can_use_for_backtest,
                blocked_modes=[] if report.can_use_for_backtest else ["BACKTEST"],
                block_reasons=[] if report.can_use_for_backtest else reasons,
                warnings=warnings,
                required_user_confirmations=confirmations,
            ),
            SchemaSafetyGateResult(
                gate_name="PAPER_TRADING",
                allowed=False,
                blocked_modes=["PAPER"],
                block_reasons=[
                    "Paper trading execution is locked in Phase 2.",
                    *reasons,
                ],
                warnings=warnings,
                required_user_confirmations=confirmations,
            ),
            SchemaSafetyGateResult(
                gate_name="REAL_TRADING",
                allowed=False,
                blocked_modes=["REAL"],
                block_reasons=[
                    "Real trading is locked in Phase 2.",
                    *reasons,
                ],
                warnings=warnings,
                required_user_confirmations=confirmations,
            ),
        ]
