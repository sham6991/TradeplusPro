"""Small status helpers for the UI Control Room."""

from __future__ import annotations

from backend.contracts.dashboard import ModeBadge, StatusItem
from backend.core.enums import AppMode


def mode_badge(mode: AppMode, *, real_locked: bool = True) -> ModeBadge:
    labels = {
        AppMode.PAPER: ("PAPER MODE — NO REAL ORDER PLACED", "paper"),
        AppMode.BACKTEST: ("BACKTEST MODE — HISTORICAL SIMULATION", "backtest"),
        AppMode.DRY_RUN: ("DRY-RUN MODE — VALIDATION ONLY", "dry-run"),
        AppMode.REAL: ("REAL MODE REVIEW — REAL ORDERS LOCKED", "danger"),
    }
    label, tone = labels.get(mode, labels[AppMode.DRY_RUN])
    return ModeBadge(
        mode=mode.value,
        label=label,
        tone=tone,
        description=(
            "Real-money order execution is locked."
            if real_locked
            else "Real-money order execution state requires review."
        ),
        real_money_active=False,
    )


def status_item(
    label: str, value: str, tone: str = "neutral", detail: str | None = None
) -> StatusItem:
    return StatusItem(label=label, value=value, tone=tone, detail=detail)
