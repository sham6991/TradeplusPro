"""Deterministic post-trade review generation."""

from backend.contracts.backtesting import CanonicalTradeResult
from backend.contracts.trade_strategy import PostTradeReview


class PostTradeReviewGenerator:
    @staticmethod
    def generate(result: CanonicalTradeResult) -> PostTradeReview:
        mistakes: list[str] = []
        good: list[str] = []
        improvements: list[str] = []
        thesis_valid = bool(result.trade_thesis and result.entry_type)
        if not result.trade_thesis:
            mistakes.append("Trade had no recorded thesis.")
        else:
            good.append("Trade thesis was recorded.")
        if result.initial_sl_trigger is None:
            mistakes.append("Initial protective SL was not recorded.")
        else:
            good.append("Initial protective SL was recorded.")
        if result.exit_reason is None:
            mistakes.append("Exit reason was not recorded.")
        if (
            result.mfe_R is not None
            and result.net_pnl is not None
            and result.mfe_R >= 1.5
            and result.net_pnl <= 0
        ):
            mistakes.append("A strong favorable excursion was given back.")
            improvements.append("Review profit-lock and exit-protection transitions.")
        error_classification = (
            "STRATEGY_ERROR"
            if not thesis_valid
            else "DATA_ISSUE"
            if result.data_quality_at_entry.value in {"UNSAFE", "UNAVAILABLE"}
            else "EXECUTION_ERROR"
            if result.entry_fill_price is None or result.exit_fill_price is None
            else "MARKET_RANDOMNESS"
        )
        thesis_result = (
            "WORKED"
            if (result.net_pnl or 0) > 0
            else "FAILED"
            if (result.net_pnl or 0) < 0
            else "INCONCLUSIVE"
        )
        return PostTradeReview(
            trade_id=result.trade_id,
            mode=result.mode,
            side=result.side,
            entry_type=result.entry_type,
            trade_thesis=result.trade_thesis,
            thesis_valid_at_entry=thesis_valid,
            thesis_result=thesis_result,
            entry_quality=result.trade_quality_grade,
            entry_timing=(
                "ON_PLAN" if result.entry_limit_price == result.entry_fill_price else "DEVIATED"
            ),
            exit_quality=(
                "PROTECTED"
                if result.net_pnl is not None and result.net_pnl >= 0
                else "LOSS_REALIZED"
            ),
            exit_reason=result.exit_reason,
            planned_vs_actual_entry=(
                f"planned={result.entry_limit_price}, actual={result.entry_fill_price}"
            ),
            planned_vs_actual_exit=(
                f"planned={result.exit_limit_price}, actual={result.exit_fill_price}"
            ),
            initial_sl_quality="RECORDED" if result.initial_sl_trigger else "MISSING",
            sl_phase_quality=("MODIFIED" if result.modifications_used else "NO_MODIFICATIONS"),
            premium_response_summary=result.premium_response or "UNAVAILABLE",
            time_stop_summary=result.time_stop_status or "UNAVAILABLE",
            mfe=result.mfe,
            mae=result.mae,
            mfe_R=result.mfe_R,
            mae_R=result.mae_R,
            charges_impact_if_available=result.charges,
            data_quality_summary=(
                f"entry={result.data_quality_at_entry.value}, "
                f"exit={result.data_quality_at_exit.value}"
            ),
            error_classification=error_classification,
            mistakes=mistakes,
            good_decisions=good,
            improvement_notes=improvements,
            should_reenter_similar_setup=thesis_valid and error_classification != "STRATEGY_ERROR",
            sample_quality=result.sample_quality,
        )
