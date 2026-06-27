"""Safe settings reset service."""

from __future__ import annotations

from backend.contracts.settings import SettingsResetResult


class SettingsResetService:
    def plan(
        self,
        *,
        scope: str,
        keys: list[str],
        secret_keys: set[str],
        active_trade: bool,
        include_credentials: bool,
    ) -> SettingsResetResult:
        if active_trade:
            return SettingsResetResult(
                success=False,
                blocked_reasons=["Reset is blocked while a trade/order is active."],
            )
        reset: list[str] = []
        skipped: list[str] = []
        for key in keys:
            if key in secret_keys and not include_credentials:
                skipped.append(key)
            elif scope in {"all", "all_non_sensitive"} or key.startswith(scope):
                reset.append(key)
        return SettingsResetResult(success=True, reset_keys=reset, skipped_keys=skipped)
