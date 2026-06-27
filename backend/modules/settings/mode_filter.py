"""Mode-aware settings filtering and mode switch guard."""

from __future__ import annotations

from backend.contracts.settings import ModeSettingsView, ModeSwitchResult, SettingsRegistryEntry
from backend.core.enums import AppMode, DangerLevel


class ModeAwareSettingsFilter:
    def filter(
        self,
        entries: list[SettingsRegistryEntry],
        *,
        mode: AppMode | None = None,
        view: str | None = None,
        include_advanced: bool = False,
        include_dangerous: bool = False,
    ) -> list[SettingsRegistryEntry]:
        normalized_view = (view or "basic").lower()
        filtered: list[SettingsRegistryEntry] = []
        for entry in entries:
            if (
                mode
                and mode not in entry.required_for_modes
                and mode not in entry.optional_for_modes
                and normalized_view != "all"
            ):
                continue
            dangerous = entry.danger_level in {DangerLevel.DANGEROUS, DangerLevel.CRITICAL}
            if dangerous and not include_dangerous:
                continue
            if normalized_view in {"basic", "simple"} and not entry.visible_in_basic_view:
                continue
            if normalized_view == "advanced" and not (
                entry.visible_in_basic_view or entry.visible_in_advanced_view or include_advanced
            ):
                continue
            filtered.append(entry)
        return filtered

    def view(
        self,
        entries: list[SettingsRegistryEntry],
        *,
        mode: AppMode,
        view: str | None = None,
        include_advanced: bool = False,
        include_dangerous: bool = False,
    ) -> ModeSettingsView:
        result = self.filter(
            entries,
            mode=mode,
            view=view,
            include_advanced=include_advanced,
            include_dangerous=include_dangerous,
        )
        dangerous_hidden = len(
            [
                item
                for item in entries
                if mode in item.required_for_modes
                and item.danger_level in {DangerLevel.DANGEROUS, DangerLevel.CRITICAL}
            ]
        ) - len(
            [
                item
                for item in result
                if item.danger_level in {DangerLevel.DANGEROUS, DangerLevel.CRITICAL}
            ]
        )
        return ModeSettingsView(
            mode=mode,
            settings=result,
            hidden_count=max(0, len(entries) - len(result)),
            dangerous_hidden_count=max(0, dangerous_hidden),
            real_order_execution_allowed=False,
        )


class ModeSwitchGuard:
    def evaluate(
        self, current_mode: AppMode, requested_mode: AppMode, runtime_state: dict[str, bool]
    ) -> ModeSwitchResult:
        reasons: list[str] = []
        actions: list[str] = []
        blockers = {
            "active_real_trade_exists": "Close/reconcile active real trade.",
            "pending_real_order_exists": "Resolve pending real broker order.",
            "broker_state_unknown": "Refresh broker state.",
            "reconciliation_required": "Run broker reconciliation.",
            "manual_intervention_detected": "Resolve manual intervention.",
            "kill_switch_locked": "Clear kill switch through the guarded flow.",
            "settings_import_pending": "Apply or discard pending import.",
            "profile_load_pending": "Apply or discard pending profile load.",
        }
        if requested_mode is AppMode.REAL and runtime_state.get("data_replay_running", False):
            blockers["data_replay_running"] = "Stop data replay before real-mode review."
        if requested_mode is not AppMode.PAPER:
            blockers["active_paper_trade_exists"] = "Close active paper trade."
            blockers["pending_paper_order_exists"] = "Resolve pending paper order."
        if requested_mode is not AppMode.BACKTEST:
            blockers["backtest_running"] = "Stop running backtest."
        for state_key, action in blockers.items():
            if runtime_state.get(state_key, False):
                reasons.append(state_key.replace("_", " "))
                actions.append(action)
        warnings = []
        if requested_mode is AppMode.REAL:
            warnings.append(
                "REAL mode requires Phase 12 RealModeService gates; "
                "broad real execution remains locked."
            )
        return ModeSwitchResult(
            allowed=not reasons,
            current_mode=current_mode,
            requested_mode=requested_mode,
            blocked=bool(reasons),
            block_reasons=reasons,
            required_actions=actions,
            warnings=warnings,
            real_order_execution_allowed=False,
        )
