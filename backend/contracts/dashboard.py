"""Dashboard contracts for the Phase 12 Control Room."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import Field

from backend.contracts.alerts import UiAlert
from backend.contracts.common import ContractModel
from backend.core.time_utils import utc_now


class ModeBadge(ContractModel):
    mode: str
    label: str
    tone: str
    description: str
    real_money_active: bool = False


class NavigationItem(ContractModel):
    item_id: str
    label: str
    route: str
    icon: str
    enabled: bool = True
    locked: bool = False
    description: str = ""


class StatusItem(ContractModel):
    label: str
    value: str
    tone: str = "neutral"
    detail: str | None = None


class ModuleCard(ContractModel):
    module_id: str
    title: str
    status: str
    status_label: str | None = None
    tone: str
    summary: str
    route: str
    primary_action: str | None = None
    secondary_action: str | None = None
    timestamp: datetime = Field(default_factory=utc_now)
    warnings: list[str] = Field(default_factory=list)
    metrics: dict[str, Any] = Field(default_factory=dict)


class SafetyChecklistItem(ContractModel):
    item_id: str
    label: str
    status: str
    required: bool = True
    blocked: bool = False
    message: str


class SafetyChecklistSnapshot(ContractModel):
    ready: bool
    real_order_execution_allowed: bool = False
    items: list[SafetyChecklistItem] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class RealModeReadinessSnapshot(ContractModel):
    mode: str = "REAL"
    title: str = "Real Mode Review"
    real_order_execution_allowed: bool = False
    real_trading_enabled: bool = False
    locked: bool = True
    checklist: SafetyChecklistSnapshot
    message: str = "Real orders are locked unless Phase 12 backend gates are armed."


class ReportFile(ContractModel):
    name: str
    path: str
    category: str
    size_bytes: int = 0
    modified_at: datetime | None = None


class RightPanelSnapshot(ContractModel):
    active_trade_summary: str
    order_status_summary: str
    emergency_locked: bool = True
    alerts: list[UiAlert] = Field(default_factory=list)


class FrontendConfig(ContractModel):
    phase: int
    api_base_path: str = "/api"
    polling_intervals_ms: dict[str, int]
    enabled_pages: list[str]
    theme: str = "institutional-light"
    real_trading_locked: bool = True
    secrets_exposed: bool = False


class AppShellSnapshot(ContractModel):
    app_name: str
    phase: int
    release_candidate_version: str = "0.14.0-rc1"
    real_mode_limitation: str = "CONTROLLED_1_LOT_ONLY"
    max_real_lots: int = 1
    real_expansion_allowed: bool = False
    current_mode: str
    mode_badge: ModeBadge
    top_status: list[StatusItem]
    navigation: list[NavigationItem]
    right_panel: RightPanelSnapshot
    bottom_status: list[StatusItem]
    theme: str
    real_trading_locked: bool = True
    generated_at: datetime = Field(default_factory=utc_now)


class ControlRoomSnapshot(ContractModel):
    app_shell: AppShellSnapshot
    module_cards: list[ModuleCard]
    alerts: list[UiAlert]
    warnings: list[str] = Field(default_factory=list)
    active_trade_summary: str
    safety_summary: SafetyChecklistSnapshot
    generated_at: datetime = Field(default_factory=utc_now)
