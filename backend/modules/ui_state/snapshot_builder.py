"""Composite UI snapshot builder."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from backend.contracts.dashboard import (
    AppShellSnapshot,
    ControlRoomSnapshot,
    FrontendConfig,
    ModuleCard,
    NavigationItem,
    RightPanelSnapshot,
    SafetyChecklistItem,
    SafetyChecklistSnapshot,
    StatusItem,
)
from backend.core.constants import CURRENT_PHASE, RELEASE_CANDIDATE_VERSION
from backend.core.enums import AppMode
from backend.modules.ui_state.health_summary import mode_badge, status_item

if TYPE_CHECKING:
    from backend.contracts.alerts import UiAlert
    from backend.core.service_container import ServiceContainer


class UiSnapshotBuilder:
    def __init__(self, container: ServiceContainer) -> None:
        self._container = container

    def navigation(self) -> list[NavigationItem]:
        items = [
            ("dashboard", "Control Room", "/dashboard", ""),
            ("connection", "Zerodha Connection", "/connection", ""),
            ("contracts", "Contracts", "/contracts", ""),
            ("market-data", "Market Data", "/market-data", ""),
            ("market-behaviour", "Market Behaviour", "/market-behaviour", ""),
            ("trade-strategy", "Trade Strategy", "/trade-strategy", ""),
            ("execution", "Broker Execution", "/execution", ""),
            ("live-ops", "Live Ops", "/live-ops", ""),
            ("paper", "Paper Trading", "/paper", ""),
            ("backtesting", "Backtesting", "/backtesting", ""),
            ("schema", "Schema", "/schema", ""),
            ("reports", "Reports", "/reports", ""),
            ("settings", "Settings", "/settings", ""),
            ("logs", "Logs / Audit", "/logs", ""),
            ("safety", "Safety Checklist", "/safety", ""),
            ("help", "Help", "/help", ""),
        ]
        return [
            NavigationItem(item_id=item_id, label=label, route=route, icon=icon)
            for item_id, label, route, icon in items
        ]

    def top_status(self) -> list[StatusItem]:
        c = self._container
        connection = c.connection_service.get_permission_matrix()
        broker = c.broker_execution_service.get_status()
        market = c.market_data_service.get_status()
        real = c.real_mode_service.get_status()
        live_ops = c.live_ops_service.get_live_ops_snapshot()
        market_source = self._market_data_source_label(connection.zerodha_connected)
        return [
            status_item("Mode", "DRY-RUN MODE — VALIDATION ONLY", "info"),
            status_item(
                "Zerodha",
                "Connected" if connection.zerodha_connected else "Disconnected",
                "success" if connection.zerodha_connected else "warning",
            ),
            status_item("Market Data", market_source, "neutral", market.message),
            status_item("Broker", f"{broker.execution_mode.value} — REAL LOCKED", "danger"),
            status_item(
                "Real Trading",
                self._real_badge(real.real_mode.value, real.real_order_allowed),
                "success" if real.real_order_allowed else "danger",
                real.real_order_block_reason or "Phase 12 RealModeService gates passed.",
            ),
            status_item("Paper", "PAPER MODE — NO REAL ORDER", "paper"),
            status_item("Backtest", "BACKTEST MODE — HISTORICAL", "backtest"),
            status_item(
                "Kill Switch",
                "TRIGGERED" if broker.kill_switch_triggered else "Clear",
                "danger" if broker.kill_switch_triggered else "success",
                "Kill switch blocks new broker actions when triggered.",
            ),
            status_item(
                "Live Ops",
                live_ops.live_ops_status.value,
                "success" if not live_ops.active_blockers else "danger",
                "; ".join(live_ops.active_blockers[:2]),
            ),
            status_item(
                "Local Time",
                datetime.now().astimezone().strftime("%H:%M:%S %Z"),
                "neutral",
                "Server-local clock used for operator display only.",
            ),
        ]

    def bottom_status(self) -> list[StatusItem]:
        return [
            status_item("Server", "http://127.0.0.1:8000", "neutral"),
            status_item("REST", "Available", "success"),
            status_item("WebSocket", "Backend managed", "neutral"),
            status_item("Polling", "Bounded 1-5s", "info"),
            status_item("Version", RELEASE_CANDIDATE_VERSION, "neutral"),
        ]

    def right_panel(self, alerts: list[UiAlert]) -> RightPanelSnapshot:
        broker = self._container.broker_execution_service.get_status()
        real = self._container.real_mode_service.get_status()
        return RightPanelSnapshot(
            active_trade_summary=(
                "One controlled real trade is active and protected."
                if real.active_real_trade_exists and real.protective_sl_confirmed
                else "No active real trade."
            ),
            order_status_summary=(
                f"Broker mode {broker.execution_mode.value}; "
                f"RealModeService: {real.real_mode.value}."
            ),
            emergency_locked=not real.real_emergency_exit_allowed,
            alerts=alerts[:5],
        )

    def safety_checklist(self) -> SafetyChecklistSnapshot:
        settings = self._container.settings
        broker = self._container.broker_execution_service.get_status()
        real = self._container.real_mode_service.get_status()
        live_ops = self._container.live_ops_service.get_live_ops_snapshot()
        items = [
            SafetyChecklistItem(
                item_id="real_trading_disabled",
                label="Real trading disabled",
                status="PASS" if not settings.real_trading_enabled else "BLOCKED",
                blocked=settings.real_trading_enabled,
                message=(
                    "`real_trading_enabled` remains false; Phase 12 uses computed "
                    "RealModeService permission instead."
                ),
            ),
            SafetyChecklistItem(
                item_id="real_order_locked",
                label="Broker master real order switch locked",
                status="PASS" if broker.real_order_placement_locked else "BLOCKED",
                blocked=not broker.real_order_placement_locked,
                message="General broker real execution remains locked outside RealModeService.",
            ),
            SafetyChecklistItem(
                item_id="computed_real_order_permission",
                label="Computed real-order permission",
                status="PASS" if real.real_order_allowed else "BLOCKED",
                blocked=not real.real_order_allowed,
                message=real.real_order_block_reason
                or "Controlled 1-lot real mode is currently armed.",
            ),
            SafetyChecklistItem(
                item_id="phase13_live_ops_readiness",
                label="Phase 13 live-ops readiness",
                status="PASS" if not live_ops.active_blockers else "BLOCKED",
                blocked=bool(live_ops.active_blockers),
                message=(
                    "Live-ops production readiness is clear."
                    if not live_ops.active_blockers
                    else "; ".join(live_ops.active_blockers[:3])
                ),
            ),
            SafetyChecklistItem(
                item_id="dry_run_validation",
                label="Dry-run validation",
                status="PASS",
                message="Dry-run validation remains the only execution preview path.",
            ),
            SafetyChecklistItem(
                item_id="secrets_masked",
                label="Secrets masked",
                status="PASS",
                message="UI snapshots never include API secret, access token, or request token.",
            ),
        ]
        return SafetyChecklistSnapshot(
            ready=all(not item.blocked for item in items),
            real_order_execution_allowed=real.real_order_allowed,
            items=items,
            warnings=[
                "Phase 12 allows only session-scoped, backend-gated, controlled 1-lot workflows.",
                "Phase 13 live-ops readiness must pass before real arming.",
                "Phase 14 is a release candidate; no real-mode expansion was added.",
                "MARKET, SL-M, MIS, CO/BO, random strikes, and persistent unlock are blocked.",
            ],
        )

    def frontend_config(self) -> FrontendConfig:
        return FrontendConfig(
            phase=CURRENT_PHASE,
            polling_intervals_ms={
                "app_shell": 3000,
                "dashboard": 3000,
                "alerts": 2000,
                "logs": 5000,
                "settings": 0,
            },
            enabled_pages=[item.route for item in self.navigation()],
        )

    def app_shell(self, alerts: list[UiAlert]) -> AppShellSnapshot:
        settings = self._container.settings
        return AppShellSnapshot(
            app_name=settings.app_name,
            phase=CURRENT_PHASE,
            current_mode=AppMode.DRY_RUN.value,
            mode_badge=mode_badge(AppMode.DRY_RUN, real_locked=True),
            top_status=self.top_status(),
            navigation=self.navigation(),
            right_panel=self.right_panel(alerts),
            bottom_status=self.bottom_status(),
            theme="institutional-light",
            real_trading_locked=(
                not self._container.real_mode_service.get_status().real_order_allowed
            ),
        )

    def dashboard(
        self, alerts: list[UiAlert], module_cards: list[ModuleCard]
    ) -> ControlRoomSnapshot:
        shell = self.app_shell(alerts)
        safety = self.safety_checklist()
        return ControlRoomSnapshot(
            app_shell=shell,
            module_cards=module_cards,
            alerts=alerts,
            warnings=safety.warnings,
            active_trade_summary=shell.right_panel.active_trade_summary,
            safety_summary=safety,
        )

    def _market_data_source_label(self, zerodha_connected: bool) -> str:
        source = self._container.settings.market_data_source_mode
        if source == "LIVE_ZERODHA" and not zerodha_connected:
            return "DISABLED — ZERODHA DISCONNECTED"
        mapping = {
            "LIVE_ZERODHA": "LIVE",
            "FAKE_REPLAY": "REPLAY/FAKE",
            "MANUAL_TEST": "MANUAL",
            "DISABLED": "DISABLED",
        }
        return mapping.get(source, source)

    @staticmethod
    def _real_badge(real_mode: str, allowed: bool) -> str:
        if allowed:
            return "REAL ARMED — 1 LOT MAX"
        mapping = {
            "REAL_REVIEW_ONLY": "REAL REVIEW ONLY",
            "REAL_LOCKED_INCIDENT": "REAL LOCKED — INCIDENT",
            "REAL_LOCKED_SESSION_EXPIRED": "REAL LOCKED — SESSION EXPIRED",
            "REAL_LOCKED_RECONCILIATION_REQUIRED": "REAL LOCKED — RECONCILIATION REQUIRED",
            "REAL_LOCKED_KILL_SWITCH": "REAL LOCKED — INCIDENT",
            "REAL_LOCKED_MANUAL_INTERVENTION": "REAL LOCKED — INCIDENT",
        }
        return mapping.get(real_mode, "REAL LOCKED")
