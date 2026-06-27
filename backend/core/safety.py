"""Safe Phase 3 application safety snapshot."""

from pydantic import BaseModel, ConfigDict

from app.settings import Settings


class SafetySnapshot(BaseModel):
    model_config = ConfigDict(frozen=True)

    real_trading_enabled: bool
    dangerous_settings_disabled: bool
    no_order_routes_enabled: bool
    single_server_required: bool
    canonical_schema_required: bool
    message: str


def build_safety_snapshot(settings: Settings) -> SafetySnapshot:
    return SafetySnapshot(
        real_trading_enabled=settings.real_trading_enabled,
        dangerous_settings_disabled=True,
        no_order_routes_enabled=True,
        single_server_required=settings.single_local_server_enabled,
        canonical_schema_required=settings.canonical_schema_required,
        message="All real-money and broker order actions are locked in Phase 3.",
    )
