"""Setup wizard engine."""

from __future__ import annotations

from backend.contracts.settings import WizardStatus, WizardStep
from backend.core.enums import AppMode


class SetupWizardEngine:
    def __init__(self) -> None:
        self._completed: set[str] = set()

    def steps(self, mode: AppMode, runtime_state: dict[str, bool]) -> list[WizardStep]:
        base: dict[AppMode, list[WizardStep]] = {
            AppMode.BACKTEST: [
                self._step(
                    mode, "schema", "Confirm schema mapping", ["schema_validation_required"]
                ),
                self._step(
                    mode, "dataset", "Select historical datasets", ["backtest_results_save_folder"]
                ),
                self._step(
                    mode, "assumptions", "Review backtest assumptions", ["same_candle_rule"]
                ),
            ],
            AppMode.PAPER: [
                self._step(
                    mode, "paper_balance", "Set paper account balance", ["paper_initial_balance"]
                ),
                self._step(mode, "paper_contracts", "Select contracts and lots", ["selected_lots"]),
                self._step(mode, "paper_fills", "Review paper fill model", ["paper_fill_model"]),
            ],
            AppMode.DRY_RUN: [
                self._step(mode, "contracts", "Select contracts and lots", ["selected_lots"]),
                self._step(
                    mode, "order_policy", "Review dry-run order policy", ["broker_execution_mode"]
                ),
                self._step(
                    mode,
                    "execution_checklist",
                    "Confirm execution checklist",
                    ["dry_run_order_validation_enabled", "require_pre_order_checklist"],
                ),
            ],
            AppMode.REAL: [
                self._step(
                    mode, "connection", "Review Zerodha connection", ["api_key", "api_secret"]
                ),
                self._step(
                    mode,
                    "risk",
                    "Review real-mode risk settings",
                    ["max_trades_before_overtrading_guard"],
                ),
                self._step(
                    mode,
                    "real_locked",
                    "Review Phase 12 real-mode gate policy",
                    [
                        "real_order_execution_enabled",
                        "real_order_placement_locked",
                        "real_controlled_1_lot_policy_enabled",
                    ],
                    blocked=True,
                    reasons=[
                        "Real order execution is locked until Phase 12 runtime gates are armed."
                    ],
                ),
            ],
        }
        steps = base[mode]
        if runtime_state.get("kill_switch_locked", False):
            steps[-1] = steps[-1].model_copy(
                update={"blocked": True, "block_reasons": ["Kill switch is locked."]}
            )
        return [
            step.model_copy(update={"complete": step.step_id in self._completed}) for step in steps
        ]

    def status(self, mode: AppMode, runtime_state: dict[str, bool]) -> WizardStatus:
        steps = self.steps(mode, runtime_state)
        completed = len([step for step in steps if step.complete])
        return WizardStatus(
            mode=mode,
            complete=completed == len(steps) and all(not step.blocked for step in steps),
            completed_steps=completed,
            total_steps=len(steps),
            steps=steps,
        )

    def complete_step(
        self, step_id: str, mode: AppMode, runtime_state: dict[str, bool]
    ) -> WizardStatus:
        matched = [step for step in self.steps(mode, runtime_state) if step.step_id == step_id]
        if not matched:
            raise ValueError("Unknown wizard step.")
        if matched[0].blocked:
            raise ValueError("; ".join(matched[0].block_reasons))
        self._completed.add(step_id)
        return self.status(mode, runtime_state)

    @staticmethod
    def _step(
        mode: AppMode,
        step_id: str,
        title: str,
        setting_keys: list[str],
        *,
        blocked: bool = False,
        reasons: list[str] | None = None,
    ) -> WizardStep:
        return WizardStep(
            step_id=step_id,
            mode=mode,
            title=title,
            description=f"{title} for {mode.value} mode.",
            setting_keys=setting_keys,
            blocked=blocked,
            block_reasons=reasons or [],
        )
