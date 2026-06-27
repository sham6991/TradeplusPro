"""Runtime dependency checks for setting changes and mode switches."""

from __future__ import annotations

from backend.contracts.settings import SettingsDependencyResult, SettingsRegistryEntry


class SettingsDependencyEngine:
    def check(
        self, entry: SettingsRegistryEntry | None, runtime_state: dict[str, bool]
    ) -> SettingsDependencyResult:
        if entry is None:
            return SettingsDependencyResult(
                allowed=False,
                setting_key="<unknown>",
                blocked=True,
                block_reasons=["Unknown setting."],
                required_actions=["Choose a registered setting key."],
            )
        reasons: list[str] = []
        actions: list[str] = []
        checks = (
            (
                entry.requires_no_active_trade,
                "active_trade_exists",
                "Close or reconcile active trade.",
            ),
            (
                entry.requires_no_pending_order,
                "pending_order_exists",
                "Resolve pending broker order.",
            ),
            (entry.requires_no_running_backtest, "backtest_running", "Stop running backtest."),
            (
                entry.requires_no_active_paper_trade,
                "active_paper_trade_exists",
                "Close active paper trade first.",
            ),
            (
                entry.requires_broker_reconciliation_clear,
                "reconciliation_required",
                "Run broker reconciliation.",
            ),
            (entry.requires_kill_switch_clear, "kill_switch_locked", "Clear kill switch safely."),
        )
        for required, state_key, action in checks:
            if required and runtime_state.get(state_key, False):
                reasons.append(state_key.replace("_", " "))
                actions.append(action)
        return SettingsDependencyResult(
            allowed=not reasons,
            setting_key=entry.setting_key,
            blocked=bool(reasons),
            block_reasons=reasons,
            required_actions=actions,
        )
