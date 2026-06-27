"""Control Room alert synthesis without trading logic."""

from __future__ import annotations

from typing import TYPE_CHECKING

from backend.contracts.alerts import UiAlert, UiAlertCenter

if TYPE_CHECKING:
    from backend.core.service_container import ServiceContainer


class UiAlertManager:
    def __init__(self, container: ServiceContainer) -> None:
        self._container = container

    def get_alerts(self) -> UiAlertCenter:
        settings = self._container.settings
        broker = self._container.broker_execution_service.get_status()
        real = self._container.real_mode_service.get_status()
        market = self._container.market_data_service.get_status()
        connection = self._container.connection_service.get_permission_matrix()
        alerts = [
            UiAlert(
                alert_id="REAL_TRADING_LOCKED",
                severity="critical",
                title="Real trading locked",
                message=real.real_order_block_reason
                or "Real Zerodha order placement is available only through Phase 12 gates.",
                source="real_mode",
                action_label="Review real-mode blockers",
                route="/safety",
                blocked=not real.real_order_allowed,
            )
        ]
        if real.real_order_allowed:
            alerts[0] = UiAlert(
                alert_id="REAL_MODE_CONTROLLED_1_LOT_ARMED",
                severity="warning",
                title="Controlled real mode armed",
                message=(
                    "Only one-lot BUY LIMIT entry, SELL SL protection, "
                    "and SELL LIMIT exits are allowed."
                ),
                source="real_mode",
                action_label="Monitor controlled session",
                route="/safety",
                blocked=False,
            )
        if not connection.zerodha_connected:
            alerts.append(
                UiAlert(
                    alert_id="ZERODHA_DISCONNECTED",
                    severity="warning",
                    title="Zerodha not connected",
                    message="Connect or validate the session before live market-data review.",
                    source="connection",
                    action_label="Open connection workflow",
                    route="/connection",
                )
            )
        if str(getattr(market, "status", "READY")) != "READY":
            alerts.append(
                UiAlert(
                    alert_id="MARKET_DATA_DEGRADED",
                    severity="warning",
                    title="Market data needs review",
                    message="Market-data status is not fully ready.",
                    source="market_data",
                    action_label="Review market data",
                    route="/market-data",
                )
            )
        if broker.kill_switch_triggered:
            alerts.append(
                UiAlert(
                    alert_id="KILL_SWITCH_TRIGGERED",
                    severity="critical",
                    title="Kill switch triggered",
                    message="New broker actions are blocked until the kill switch is safely reset.",
                    source="broker_execution",
                    action_label="Review kill switch",
                    route="/safety",
                    blocked=True,
                )
            )
        if settings.real_trading_enabled:
            alerts.append(
                UiAlert(
                    alert_id="UNEXPECTED_REAL_TRADING_FLAG",
                    severity="critical",
                    title="Unexpected real trading flag",
                    message=(
                        "The static real_trading_enabled flag must remain disabled; "
                        "Phase 12 uses computed backend gates."
                    ),
                    source="settings",
                    action_label="Review dangerous settings",
                    route="/settings",
                    blocked=True,
                )
            )
        if real.incident_lock:
            alerts.append(
                UiAlert(
                    alert_id="REAL_MODE_INCIDENT_LOCK",
                    severity="critical",
                    title="Real mode incident lock",
                    message=real.real_order_block_reason,
                    source="real_mode",
                    action_label="Review incident",
                    route="/safety",
                    blocked=True,
                )
            )
        return UiAlertCenter(
            alerts=alerts,
            critical_count=len([item for item in alerts if item.severity == "critical"]),
            warning_count=len([item for item in alerts if item.severity == "warning"]),
        )
