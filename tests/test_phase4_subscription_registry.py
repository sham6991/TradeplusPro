from backend.contracts.subscriptions import (
    RegisterSubscriptionRequest,
    SubscriptionMode,
    SubscriptionRecord,
    SubscriptionRole,
)
from backend.modules.market_data.subscriptions import SubscriptionManager


def test_subscription_role_defaults_and_explicit_registry() -> None:
    ce = RegisterSubscriptionRequest(
        instrument_token=1,
        tradingsymbol="NIFTYCE",
        exchange="NFO",
        role=SubscriptionRole.SELECTED_CE,
    )
    spot = RegisterSubscriptionRequest(
        instrument_token=2,
        tradingsymbol="NIFTY 50",
        exchange="NSE",
        role=SubscriptionRole.NIFTY_SPOT_CONFIRMATION,
    )
    assert ce.mode is SubscriptionMode.FULL
    assert spot.mode is SubscriptionMode.QUOTE

    registry = SubscriptionManager()
    record = registry.register_subscription(
        SubscriptionRecord(
            instrument_token=1,
            tradingsymbol="NIFTYCE",
            exchange="NFO",
            role=SubscriptionRole.SELECTED_CE,
            mode=SubscriptionMode.FULL,
        )
    )
    assert registry.get_subscription(1) == record
    assert registry.build_zerodha_subscribe_request()[SubscriptionMode.FULL] == [1]
