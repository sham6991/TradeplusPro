"""Build module card snapshots from existing backend services."""

from __future__ import annotations

from typing import TYPE_CHECKING

from backend.contracts.dashboard import ModuleCard

if TYPE_CHECKING:
    from backend.core.service_container import ServiceContainer


class UiDashboardAdapter:
    def __init__(self, container: ServiceContainer) -> None:
        self._container = container

    def get_module_cards(self) -> list[ModuleCard]:
        c = self._container
        connection = c.connection_service.get_permission_matrix()
        market = c.market_data_service.get_status()
        behaviour = c.market_behaviour_service.get_current_decision()
        strategy = c.trade_strategy_service.get_current_decision()
        strategy_status = c.trade_strategy_service.get_status()
        broker = c.broker_execution_service.get_status()
        real = c.real_mode_service.get_status()
        live_ops = c.live_ops_service.get_live_ops_snapshot()
        paper = c.paper_broker_service.get_status()
        backtest = c.backtesting_service.get_status()
        settings = c.settings_service.get_wizard_status()
        return [
            ModuleCard(
                module_id="connection",
                title="Zerodha Connection",
                status="CONNECTED" if connection.zerodha_connected else "DISCONNECTED",
                tone="success" if connection.zerodha_connected else "warning",
                summary="Session and credential state are managed by the backend.",
                route="/connection",
                primary_action="Connect / Validate",
                metrics={"real_order_allowed": connection.real_order_allowed},
            ),
            ModuleCard(
                module_id="market_data",
                title="Market Data Health",
                status=self._market_status_label(c.connection_service.get_permission_matrix().zerodha_connected),
                status_label=self._market_status_label(
                    c.connection_service.get_permission_matrix().zerodha_connected
                ),
                tone="success" if str(market.status) == "READY" else "warning",
                summary=market.message,
                route="/market-data",
                metrics=market.model_dump(mode="json"),
            ),
            ModuleCard(
                module_id="market_behaviour",
                title="Market Behaviour",
                status=behaviour.trade_permission.value,
                tone="info",
                summary="Permission-only Module 1 decision with reasons.",
                route="/market-behaviour",
                metrics={
                    "confidence": behaviour.final_confidence_score,
                    "preferred_side": behaviour.preferred_side.value,
                },
            ),
            ModuleCard(
                module_id="trade_strategy",
                title="Trade Strategy",
                status=strategy.entry_readiness.value,
                tone="info",
                summary="Module 2 thesis and entry/exit plan; no order placement.",
                route="/trade-strategy",
                metrics={
                    "side": strategy.side.value,
                    "trade_allowed": strategy.trade_allowed,
                    "broker_execution_locked": strategy_status.broker_execution_locked,
                },
            ),
            ModuleCard(
                module_id="broker_execution",
                title="Broker Execution",
                status=broker.execution_mode.value,
                tone="danger" if broker.real_order_placement_locked else "warning",
                summary=(
                    "Dry-run/fake execution owns general broker writes; "
                    "real mode is gated separately."
                ),
                route="/execution",
                primary_action="Open Dry-Run Panel",
                metrics=broker.model_dump(mode="json"),
            ),
            ModuleCard(
                module_id="real_mode",
                title="Real Mode Safety",
                status=real.real_mode.value,
                status_label=(
                    "REAL ARMED — 1 LOT MAX" if real.real_order_allowed else "REAL LOCKED"
                ),
                tone="success" if real.real_order_allowed else "danger",
                summary=(
                    "Controlled 1-lot backend gate is armed."
                    if real.real_order_allowed
                    else real.real_order_block_reason
                ),
                route="/safety",
                primary_action="Review Real Mode Gates",
                metrics=real.model_dump(mode="json"),
                warnings=real.warnings,
            ),
            ModuleCard(
                module_id="live_ops",
                title="Live Ops Supervisor",
                status=live_ops.live_ops_status.value,
                tone="success" if not live_ops.active_blockers else "danger",
                summary=(
                    "Phase 13 production readiness is clear for controlled 1-lot."
                    if not live_ops.active_blockers
                    else "; ".join(live_ops.active_blockers[:2])
                ),
                route="/live-ops",
                primary_action="Review Live Ops",
                metrics=live_ops.model_dump(mode="json"),
                warnings=live_ops.active_warnings,
            ),
            ModuleCard(
                module_id="paper",
                title="Paper Trading",
                status=str(paper.module_status),
                tone="paper",
                summary=paper.message,
                route="/paper",
                metrics=paper.model_dump(mode="json"),
            ),
            ModuleCard(
                module_id="backtesting",
                title="Backtesting",
                status=str(backtest.module_status),
                tone="backtest",
                summary=backtest.message,
                route="/backtesting",
                metrics=backtest.model_dump(mode="json"),
            ),
            ModuleCard(
                module_id="settings",
                title="Settings & Setup",
                status="COMPLETE" if settings.complete else "REVIEW",
                tone="success" if settings.complete else "warning",
                summary="Central settings governance, profiles, audit, and wizard.",
                route="/settings",
                metrics=settings.model_dump(mode="json"),
            ),
        ]

    def _market_status_label(self, zerodha_connected: bool) -> str:
        source = self._container.settings.market_data_source_mode
        if source == "LIVE_ZERODHA" and not zerodha_connected:
            return "DISABLED — ZERODHA DISCONNECTED"
        source_label = {
            "LIVE_ZERODHA": "LIVE",
            "FAKE_REPLAY": "REPLAY/FAKE",
            "MANUAL_TEST": "MANUAL",
            "DISABLED": "DISABLED",
        }.get(source, source)
        return f"READY — {source_label}"
