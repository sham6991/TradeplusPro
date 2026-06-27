"""Settings profile manager."""

from __future__ import annotations

from backend.contracts.settings import SettingsProfile
from backend.core.enums import AppMode


class SettingsProfileManager:
    def __init__(self) -> None:
        self._profiles = self._built_ins()

    def _built_ins(self) -> dict[str, SettingsProfile]:
        profiles = [
            SettingsProfile(
                profile_id="SAFE_BEGINNER",
                display_name="Safe Beginner",
                description="Lowest-risk defaults for first setup.",
                mode=AppMode.DRY_RUN,
                settings={"selected_lots": 1, "broker_execution_mode": "DRY_RUN"},
            ),
            SettingsProfile(
                profile_id="SCALPING_PAPER",
                display_name="Scalping Paper",
                description="Paper scalping with realistic fills.",
                mode=AppMode.PAPER,
                settings={"selected_trade_mode": "SCALPING", "paper_fill_model": "REALISTIC"},
            ),
            SettingsProfile(
                profile_id="TREND_RIDE_PAPER",
                display_name="Trend Ride Paper",
                description="Paper trend ride with conservative assumptions.",
                mode=AppMode.PAPER,
                settings={"selected_trade_mode": "TREND_RIDE", "paper_fill_model": "REALISTIC"},
            ),
            SettingsProfile(
                profile_id="SCALPING_REAL_CONSERVATIVE",
                display_name="Scalping Real Conservative",
                description=(
                    "Phase 12 real-mode review profile; controlled unlock is runtime-gated."
                ),
                mode=AppMode.REAL,
                settings={
                    "selected_trade_mode": "SCALPING",
                    "real_order_execution_enabled": False,
                    "real_order_placement_locked": True,
                },
                real_ready=False,
                warnings=["Broad real execution remains locked; Phase 12 requires runtime gates."],
            ),
            SettingsProfile(
                profile_id="TREND_RIDE_REAL_CONSERVATIVE",
                display_name="Trend Ride Real Conservative",
                description=(
                    "Trend ride Phase 12 real-mode review profile; "
                    "controlled unlock is runtime-gated."
                ),
                mode=AppMode.REAL,
                settings={
                    "selected_trade_mode": "TREND_RIDE",
                    "real_order_execution_enabled": False,
                    "real_order_placement_locked": True,
                },
                real_ready=False,
                warnings=["Broad real execution remains locked; Phase 12 requires runtime gates."],
            ),
            SettingsProfile(
                profile_id="BACKTEST_REALISTIC",
                display_name="Backtest Realistic",
                description="Backtest with realistic fills and charges.",
                mode=AppMode.BACKTEST,
                settings={
                    "backtest_default_fill_model": "REALISTIC",
                    "backtest_charges_enabled": True,
                },
            ),
            SettingsProfile(
                profile_id="BACKTEST_CONSERVATIVE",
                display_name="Backtest Conservative",
                description="Backtest with conservative fill assumptions.",
                mode=AppMode.BACKTEST,
                settings={
                    "backtest_default_fill_model": "CONSERVATIVE",
                    "same_candle_rule": "CONSERVATIVE_ADVERSE_FIRST",
                },
            ),
            SettingsProfile(
                profile_id="DEBUG_OPTIMISTIC",
                display_name="Debug Optimistic",
                description="Debug-only optimistic assumptions; not real-ready.",
                mode=AppMode.BACKTEST,
                settings={"backtest_default_fill_model": "OPTIMISTIC"},
                dangerous=True,
                real_ready=False,
                warnings=["Optimistic results cannot count for real readiness."],
            ),
        ]
        return {profile.profile_id: profile for profile in profiles}

    def list_profiles(self) -> list[SettingsProfile]:
        return list(self._profiles.values())

    def get(self, profile_id: str) -> SettingsProfile | None:
        return self._profiles.get(profile_id)

    def save_custom(self, profile: SettingsProfile) -> SettingsProfile:
        custom = profile.model_copy(update={"built_in": False})
        self._profiles[custom.profile_id] = custom
        return custom
