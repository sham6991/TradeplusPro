"""Phase 3 capability derivation."""

from backend.contracts.connection import ZerodhaCapabilityFlags


def capability_flags(session_valid: bool) -> ZerodhaCapabilityFlags:
    return ZerodhaCapabilityFlags(
        can_fetch_profile=session_valid,
        can_fetch_margins=False,
        can_fetch_instruments=session_valid,
        can_fetch_historical=session_valid,
        can_use_websocket=session_valid,
        can_place_orders=False,
        can_modify_orders=False,
        can_cancel_orders=False,
        can_fetch_positions=False,
        can_fetch_orderbook=False,
    )
