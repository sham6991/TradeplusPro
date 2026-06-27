"""Trade thesis construction and validation."""

from backend.contracts.trade_strategy import (
    EntryType,
    TradeQualityGrade,
    TradeStrategyContext,
    TradeThesis,
)
from backend.core.enums import TradePermission, TradeSide


class TradeThesisBuilder:
    def build(
        self,
        context: TradeStrategyContext,
        entry_type: EntryType = EntryType.NO_VALID_ENTRY,
    ) -> TradeThesis:
        market = context.market_decision
        side = context.selected_side
        invalid: list[str] = []
        if side is TradeSide.NONE:
            invalid.append("No directional side is selected.")
        if not market.active_playbook or market.active_playbook.startswith("NO_TRADE"):
            invalid.append("Module 1 has no active directional playbook.")
        if market.trade_permission in {TradePermission.NO_TRADE, TradePermission.WAIT}:
            invalid.append(f"Module 1 permission is {market.trade_permission.value}.")
        if entry_type is EntryType.NO_VALID_ENTRY:
            invalid.append("No valid entry type is classified.")
        direction = "Bullish" if side is TradeSide.CE else "Bearish"
        premium = "CE" if side is TradeSide.CE else "PE"
        thesis_name = (
            f"{direction} {market.active_playbook or 'unconfirmed'} "
            f"{entry_type.value.replace('_ENTRY', '').replace('_', ' ').title()}"
        )
        return TradeThesis(
            side=side,
            thesis_name=thesis_name,
            active_playbook=market.active_playbook,
            selected_mode=context.selected_mode,
            entry_type=entry_type,
            entry_reason=[
                f"Module 1 permission is {market.trade_permission.value}.",
                f"Active playbook is {market.active_playbook or 'missing'}.",
                *market.ready_reasons[:3],
            ],
            expected_behaviour=[
                f"Nifty futures should continue in the {direction.lower()} direction.",
                f"Selected {premium} premium should expand within the planned time stop.",
                "Selected premium spread and structure should remain usable.",
            ],
            invalidation_reason=[
                "Futures breaks the playbook invalidation structure.",
                f"Selected {premium} premium breaks its option structure or stalls materially.",
                "Opposite premium strength confirms a directional reversal.",
            ],
            continuation_confirmation=list(
                market.confirmation_requirements
                or ["Closed-candle continuation and premium expansion."]
            ),
            early_protection_trigger=[
                "Premium stalls while futures should be progressing.",
                "Spread widens or opposite premium begins outperforming.",
            ],
            hard_exit_trigger=[
                "Thesis structure is invalidated.",
                "Premium response becomes dangerous.",
                "Data or protective-order state becomes unsafe.",
            ],
            management_plan=[
                "Give the initial structure stop breathing room.",
                "Do not move to breakeven before the trade proves itself.",
                "Use time stop, premium response, and adaptive SL phases.",
            ],
            data_dependencies=[
                "Fresh canonical selected-option quote.",
                "Closed canonical Nifty futures candles.",
                "Instrument lot size and tick size.",
            ],
            confidence_dependencies=[
                "Module 1 permission remains valid.",
                "Selected mode and contract remain suitable.",
            ],
            thesis_quality=(TradeQualityGrade.A if not invalid else TradeQualityGrade.NO_TRADE),
            thesis_valid=not invalid,
            invalid_reasons=invalid,
            user_explanation=(
                f"{thesis_name}. Entry remains conditional on contract, zone, "
                "premium, spread, SL, and reward-risk validation."
                if not invalid
                else "Trade thesis blocked: " + "; ".join(invalid)
            ),
        )


class TradeThesisValidator:
    @staticmethod
    def validate(thesis: TradeThesis) -> tuple[bool, list[str]]:
        reasons = list(thesis.invalid_reasons)
        if not thesis.invalidation_reason:
            reasons.append("Thesis has no invalidation conditions.")
        if not thesis.management_plan:
            reasons.append("Thesis has no management plan.")
        if not thesis.expected_behaviour:
            reasons.append("Thesis has no expected premium behaviour.")
        return not reasons and thesis.thesis_valid, list(dict.fromkeys(reasons))
