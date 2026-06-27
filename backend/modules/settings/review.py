"""Mode readiness review engine."""

from __future__ import annotations

from backend.contracts.settings import ModeReview, ModeReviewItem
from backend.core.enums import AppMode


class ModeReadinessReviewEngine:
    def review(self, mode: AppMode, runtime_state: dict[str, bool]) -> ModeReview:
        items_by_mode: dict[AppMode, list[ModeReviewItem]] = {
            AppMode.PAPER: [
                self._item("balance", "Paper balance", "READY", "Paper balance is configured."),
                self._item(
                    "contracts", "Contracts and lots", "REVIEW", "Confirm selected CE/PE and lots."
                ),
                self._item(
                    "fill_model", "Paper fill model", "READY", "Paper fill model is governed."
                ),
            ],
            AppMode.BACKTEST: [
                self._item(
                    "schema", "Schema mapping", "READY", "Canonical schema validation is required."
                ),
                self._item(
                    "assumptions",
                    "Backtest assumptions",
                    "REVIEW",
                    "Review same-candle and fill assumptions.",
                ),
            ],
            AppMode.DRY_RUN: [
                self._item(
                    "order_validation",
                    "Dry-run validation",
                    "READY",
                    "Dry-run order validation is enabled.",
                ),
                self._item(
                    "tick_lot",
                    "Tick and lot validation",
                    "READY",
                    "Broker policy validates tick and lot sizes.",
                ),
                self._item("real_lock", "Real lock", "LOCKED", "Real execution is locked."),
            ],
            AppMode.REAL: [
                self._item(
                    "connection",
                    "Zerodha connection",
                    "REVIEW",
                    "Session must be valid before real review.",
                ),
                self._item(
                    "reconciliation",
                    "Broker reconciliation",
                    "REVIEW",
                    "Reconciliation must be clear.",
                ),
                self._item(
                    "real_execution",
                    "Real order execution gates",
                    "LOCKED",
                    "Real order execution is locked until Phase 12 RealModeService gates pass.",
                    blocked=True,
                ),
            ],
        }
        items = items_by_mode[mode]
        blocked = [item.message for item in items if item.blocked]
        if runtime_state.get("kill_switch_locked", False):
            blocked.append("Kill switch is locked.")
        return ModeReview(
            mode=mode,
            ready=not blocked and mode is not AppMode.REAL,
            real_order_execution_allowed=False,
            items=items,
            warnings=(
                ["REAL mode requires backend readiness, confirmation, session, and gate tokens."]
                if mode is AppMode.REAL
                else []
            ),
            blocked_reasons=blocked,
        )

    @staticmethod
    def _item(
        item_id: str,
        label: str,
        status: str,
        message: str,
        *,
        blocked: bool = False,
    ) -> ModeReviewItem:
        return ModeReviewItem(
            item_id=item_id,
            label=label,
            status=status,
            message=message,
            blocked=blocked,
        )
