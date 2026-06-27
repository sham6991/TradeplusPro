"""Fail-closed Phase 12 real execution gate."""

from __future__ import annotations

from datetime import datetime

from backend.contracts.real_mode import (
    RealGateAction,
    RealGateToken,
    RealOrderActionRequest,
    RealUnlockSession,
)


class RealExecutionGate:
    def validate_policy(
        self,
        request: RealOrderActionRequest,
        action: RealGateAction,
        session: RealUnlockSession,
    ) -> list[str]:
        reasons: list[str] = []
        quantity = request.lots * request.lot_size
        selected_contracts = {session.selected_ce_contract, session.selected_pe_contract}
        if request.tradingsymbol not in selected_contracts:
            reasons.append("Unselected/random contract blocked.")
        if request.lots > session.max_lots_allowed:
            reasons.append("More than one lot is blocked by default.")
        if quantity > session.max_lots_allowed * session.lot_size:
            reasons.append("Quantity exceeds controlled 1-lot policy.")
        if request.product != session.allowed_product:
            reasons.append("Only NRML product is allowed.")
        if request.variety != session.allowed_variety:
            reasons.append("Only regular variety is allowed.")
        if request.exchange != "NFO":
            reasons.append("Only NFO options are allowed.")
        if action == RealGateAction.ENTRY and request.order_type != "LIMIT":
            reasons.append("Real entry must be BUY LIMIT only.")
        if action == RealGateAction.PROTECTIVE_SL and request.order_type != "SL":
            reasons.append("Protective stoploss must be SELL SL only.")
        if action in {RealGateAction.EXIT, RealGateAction.EMERGENCY_EXIT} and (
            request.order_type != "LIMIT"
        ):
            reasons.append("Real exit must be SELL LIMIT only.")
        if request.order_type in {"MARKET", "SL-M"}:
            reasons.append("MARKET and SL-M orders are blocked.")
        return reasons

    def validate_token(
        self,
        token: RealGateToken | None,
        *,
        action: RealGateAction,
        request: RealOrderActionRequest,
        now: datetime,
        session_id: str,
    ) -> list[str]:
        if token is None:
            return ["Fresh real execution gate token is required."]
        reasons: list[str] = []
        if token.consumed:
            reasons.append("Gate token was already consumed.")
        if token.expires_at <= now:
            reasons.append("Gate token expired.")
        if token.action_type != action:
            reasons.append("Gate token action mismatch.")
        if token.real_unlock_session_id != session_id:
            reasons.append("Gate token unlock session mismatch.")
        if token.selected_contract != request.tradingsymbol:
            reasons.append("Gate token selected contract mismatch.")
        if token.quantity != request.lots * request.lot_size:
            reasons.append("Gate token quantity mismatch.")
        if token.price is not None and request.price != token.price:
            reasons.append("Gate token price mismatch.")
        if token.trigger_price is not None and request.trigger_price != token.trigger_price:
            reasons.append("Gate token trigger price mismatch.")
        return reasons
