"""Phase 14 backend UI state composition without frontend decision logic."""

from __future__ import annotations

from typing import TYPE_CHECKING

from backend.contracts.alerts import UiAlertCenter
from backend.contracts.common import ModuleStatusSnapshot
from backend.contracts.dashboard import (
    AppShellSnapshot,
    ControlRoomSnapshot,
    FrontendConfig,
    ModuleCard,
    NavigationItem,
    RealModeReadinessSnapshot,
    ReportFile,
    RightPanelSnapshot,
    SafetyChecklistSnapshot,
    StatusItem,
)
from backend.contracts.ui import UiStateSnapshot
from backend.core.enums import ModuleStatus
from backend.modules.ui_state.action_router import UiActionRouter
from backend.modules.ui_state.alert_manager import UiAlertManager
from backend.modules.ui_state.dashboard_adapter import UiDashboardAdapter
from backend.modules.ui_state.report_file_manager import UiReportFileManager
from backend.modules.ui_state.snapshot_builder import UiSnapshotBuilder

if TYPE_CHECKING:
    from backend.core.service_container import ServiceContainer


class UiStateService:
    def __init__(self, container: ServiceContainer) -> None:
        self._container = container
        self._alerts = UiAlertManager(container)
        self._dashboard = UiDashboardAdapter(container)
        self._builder = UiSnapshotBuilder(container)
        self._reports = UiReportFileManager()
        self._actions = UiActionRouter()

    def get_status(self) -> ModuleStatusSnapshot:
        return ModuleStatusSnapshot(
            module="ui_state",
            status=ModuleStatus.READY,
            message="Phase 14 release-candidate Control Room UI snapshots are available.",
        )

    def get_dashboard_snapshot(self) -> UiStateSnapshot:
        return UiStateSnapshot(
            app=self._container.get_app_snapshot(),
            module_statuses=self._container.get_module_statuses(),
        )

    def get_app_shell_snapshot(self) -> AppShellSnapshot:
        return self._builder.app_shell(self.get_alerts().alerts)

    def get_control_room_snapshot(self) -> ControlRoomSnapshot:
        return self._builder.dashboard(self.get_alerts().alerts, self.get_module_cards())

    def get_module_cards(self) -> list[ModuleCard]:
        return self._dashboard.get_module_cards()

    def get_alerts(self) -> UiAlertCenter:
        return self._alerts.get_alerts()

    def get_top_status(self) -> list[StatusItem]:
        return self._builder.top_status()

    def get_bottom_status(self) -> list[StatusItem]:
        return self._builder.bottom_status()

    def get_right_panel_snapshot(self) -> RightPanelSnapshot:
        return self._builder.right_panel(self.get_alerts().alerts)

    def get_safety_checklist(self) -> SafetyChecklistSnapshot:
        return self._builder.safety_checklist()

    def get_real_mode_readiness(self) -> RealModeReadinessSnapshot:
        status = self._container.real_mode_service.get_status()
        return RealModeReadinessSnapshot(
            real_order_execution_allowed=status.real_order_allowed,
            real_trading_enabled=status.real_order_allowed,
            locked=not status.real_order_allowed,
            checklist=self.get_safety_checklist(),
            message=status.real_order_block_reason
            or "Controlled 1-lot real mode is armed by backend gates.",
        )

    def get_report_files(self) -> list[ReportFile]:
        return self._reports.list_reports()

    def get_ui_navigation(self) -> list[NavigationItem]:
        return self._builder.navigation()

    def get_frontend_config(self) -> FrontendConfig:
        return self._builder.frontend_config()

    def get_safe_action_catalog(self) -> list[dict[str, object]]:
        return self._actions.get_action_catalog()
