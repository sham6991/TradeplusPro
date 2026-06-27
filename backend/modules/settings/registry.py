"""Central settings registry builder and read model."""

from __future__ import annotations

from typing import Any

from app.settings import Settings
from backend.contracts.settings import (
    SECRET_KEYS,
    SECRET_MASK,
    SettingsRegistryEntry,
    SettingsRegistrySnapshot,
)
from backend.core.enums import AppMode, DangerLevel, ModuleOwner, SettingLevel, SettingValueType
from backend.modules.settings.defaults import (
    allowed_values_for,
    category_for,
    danger_for,
    default_values,
    description_for,
    infer_value_type,
    level_for,
    min_max_for,
    modes_for,
    owner_for,
    tooltip_for,
)
from backend.modules.settings.duplicate_detector import DuplicateSettingsDetector


class SettingsRegistry:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._defaults = default_values()
        self._overrides: dict[str, Any] = {}
        self._detector = DuplicateSettingsDetector()
        self._entries = self._build_entries()
        self._detector.assert_no_blocking_duplicates(list(self._entries.values()))

    def _build_entries(self) -> dict[str, SettingsRegistryEntry]:
        entries: dict[str, SettingsRegistryEntry] = {}
        for key, field_info in type(self._settings).model_fields.items():
            current = getattr(self._settings, key)
            default = getattr(self._defaults, key)
            danger = danger_for(key, current)
            level = level_for(key, danger)
            required, optional = modes_for(key)
            allowed = allowed_values_for(key)
            min_value, max_value = min_max_for(key, field_info)
            entries[key] = SettingsRegistryEntry(
                setting_key=key,
                display_name=key.replace("_", " ").title(),
                module_owner=owner_for(key),
                category=category_for(key),
                subcategory=self._subcategory_for(key),
                description=description_for(key),
                tooltip=tooltip_for(key, danger),
                default_value=default,
                current_value=current,
                value_type=infer_value_type(current, key),
                allowed_values=allowed,
                min_value=min_value,
                max_value=max_value,
                unit=self._unit_for(key),
                required_for_modes=required,
                optional_for_modes=optional,
                visible_in_basic_view=level in {SettingLevel.ESSENTIAL, SettingLevel.IMPORTANT}
                and danger not in {DangerLevel.DANGEROUS, DangerLevel.CRITICAL},
                visible_in_advanced_view=danger
                not in {DangerLevel.DANGEROUS, DangerLevel.CRITICAL},
                visible_in_expert_view=True,
                danger_level=danger,
                setting_level=level,
                requires_confirmation=danger in {DangerLevel.DANGEROUS, DangerLevel.CRITICAL},
                requires_restart=key in {"local_server_host", "local_server_port"},
                requires_reconnect=key
                in {
                    "api_key",
                    "api_secret",
                    "kite_callback_path",
                    "websocket_auto_connect_after_login",
                    "websocket_auto_reconnect_enabled",
                }
                or key.startswith("static_ip"),
                requires_no_active_trade=key.startswith(("selected_", "allow_real", "real_order")),
                requires_no_pending_order=key.startswith(("selected_", "broker_", "real_order")),
                requires_no_running_backtest=key.startswith(
                    ("backtest", "same_candle", "intrabar")
                ),
                requires_no_active_paper_trade=key.startswith("paper_")
                or key == "paper_initial_balance",
                requires_broker_reconciliation_clear=key.startswith(("real_", "broker_")),
                requires_kill_switch_clear=key.startswith(("real_", "broker_")),
                validation_rule=self._validation_rule_for(key),
                dependency_rule="Runtime blockers are evaluated before a setting is applied.",
                affects_modules=[owner_for(key), ModuleOwner.MODULE_9_SETTINGS],
                affected_capabilities=self._capabilities_for(key),
                safe_default_reason=self._safe_default_for(key, default, danger),
                sensitive=False,
                secret=False,
                exportable=True,
                importable=True,
                introduced_in_phase=10,
            )
        for key in SECRET_KEYS:
            if key not in entries:
                entries[key] = self._secret_entry(key)
        for key in {
            "bypass_pre_order_checklist",
            "bypass_duplicate_guard",
            "bypass_reconciliation",
            "allow_real_orders_phase9",
        }:
            if key not in entries:
                entries[key] = self._virtual_locked_entry(key)
        return entries

    def _secret_entry(self, key: str) -> SettingsRegistryEntry:
        return SettingsRegistryEntry(
            setting_key=key,
            display_name=key.replace("_", " ").title(),
            module_owner=ModuleOwner.MODULE_7_CONNECTION,
            category="Connection",
            subcategory="Credentials",
            description=description_for(key),
            tooltip="Secret credential metadata only; value is never returned by settings APIs.",
            default_value="[NOT_CONFIGURED]",
            current_value=SECRET_MASK,
            value_type=SettingValueType.SECRET,
            required_for_modes=[AppMode.REAL],
            optional_for_modes=[AppMode.DRY_RUN],
            visible_in_basic_view=key in {"api_key", "api_secret"},
            visible_in_advanced_view=True,
            visible_in_expert_view=True,
            danger_level=DangerLevel.CRITICAL,
            setting_level=SettingLevel.ESSENTIAL,
            requires_confirmation=True,
            requires_reconnect=True,
            validation_rule="Write-only through the connection credential workflow.",
            dependency_rule="Requires reconnect before live broker review.",
            affects_modules=[ModuleOwner.MODULE_7_CONNECTION, ModuleOwner.SECURITY],
            affected_capabilities=["zerodha_login", "session_validation"],
            safe_default_reason=(
                "No credential value is stored or exposed by the public settings API."
            ),
            sensitive=True,
            secret=True,
            exportable=False,
            importable=False,
            introduced_in_phase=3,
        )

    def _virtual_locked_entry(self, key: str) -> SettingsRegistryEntry:
        return SettingsRegistryEntry(
            setting_key=key,
            display_name=key.replace("_", " ").title(),
            module_owner=ModuleOwner.MODULE_9_SETTINGS,
            category="Real Mode",
            subcategory="Phase Locks",
            description=description_for(key),
            tooltip=tooltip_for(key, DangerLevel.DANGEROUS),
            default_value=False,
            current_value=False,
            value_type=SettingValueType.BOOLEAN,
            required_for_modes=[AppMode.REAL],
            optional_for_modes=[AppMode.DRY_RUN],
            visible_in_basic_view=False,
            visible_in_advanced_view=False,
            visible_in_expert_view=True,
            danger_level=DangerLevel.DANGEROUS,
            setting_level=SettingLevel.DANGEROUS,
            requires_confirmation=True,
            requires_no_active_trade=True,
            requires_no_pending_order=True,
            requires_broker_reconciliation_clear=True,
            requires_kill_switch_clear=True,
            validation_rule="Virtual phase-lock key; cannot be enabled in Phase 12.",
            dependency_rule="Requires no active trade/order and clear broker state.",
            affects_modules=[ModuleOwner.MODULE_3_BROKER_EXECUTION, ModuleOwner.MODULE_9_SETTINGS],
            affected_capabilities=["broker_execution", "settings_governance"],
            safe_default_reason="False prevents bypassing broker safety guards.",
            introduced_in_phase=10,
        )

    def set_value(self, key: str, value: Any) -> SettingsRegistryEntry:
        if key not in self._entries:
            raise KeyError(key)
        self._overrides[key] = value
        entry = self._entries[key]
        updated = entry.model_copy(update={"current_value": self.mask_value(key, value)})
        self._entries[key] = updated
        return updated

    def reset_value(self, key: str) -> SettingsRegistryEntry:
        if key not in self._entries:
            raise KeyError(key)
        self._overrides.pop(key, None)
        entry = self._entries[key]
        updated = entry.model_copy(update={"current_value": entry.default_value})
        self._entries[key] = updated
        return updated

    def get_value(self, key: str) -> Any:
        if key in SECRET_KEYS:
            return SECRET_MASK
        if key in self._overrides:
            return self._overrides[key]
        if key in self._entries:
            return self._entries[key].current_value
        raise KeyError(key)

    def get_entry(self, key: str) -> SettingsRegistryEntry | None:
        return self._entries.get(key)

    def list_entries(self) -> list[SettingsRegistryEntry]:
        return list(self._entries.values())

    def snapshot(self) -> SettingsRegistrySnapshot:
        entries = self.list_entries()
        duplicates = self._detector.detect(entries)
        return SettingsRegistrySnapshot(
            total_settings=len(entries),
            duplicates=duplicates,
            exact_duplicate_count=len(
                [item for item in duplicates if item.duplicate_group_id.startswith("exact:")]
            ),
            semantic_duplicate_count=len(
                [item for item in duplicates if item.duplicate_group_id.startswith("semantic:")]
            ),
            dangerous_count=len(
                [
                    item
                    for item in entries
                    if item.danger_level in {DangerLevel.DANGEROUS, DangerLevel.CRITICAL}
                ]
            ),
            secret_count=len([item for item in entries if item.secret]),
            entries=entries,
        )

    def exportable_values(
        self, *, include_secrets: bool = False
    ) -> tuple[dict[str, Any], list[str]]:
        values: dict[str, Any] = {}
        excluded: list[str] = []
        for entry in self.list_entries():
            if entry.secret or entry.sensitive or not entry.exportable:
                excluded.append(entry.setting_key)
                if include_secrets:
                    values[entry.setting_key] = SECRET_MASK
                continue
            values[entry.setting_key] = self.get_value(entry.setting_key)
        return values, sorted(set(excluded))

    @staticmethod
    def mask_value(key: str, value: Any) -> Any:
        return SECRET_MASK if key in SECRET_KEYS else value

    @staticmethod
    def _subcategory_for(key: str) -> str:
        if "order" in key:
            return "Orders"
        if "websocket" in key:
            return "WebSocket"
        if "balance" in key:
            return "Balance"
        if "secret" in key or "token" in key or "credential" in key:
            return "Credentials"
        return "General"

    @staticmethod
    def _unit_for(key: str) -> str | None:
        if key.endswith("_ms"):
            return "ms"
        if key.endswith("_seconds"):
            return "seconds"
        if key.endswith("_minutes"):
            return "minutes"
        if key.endswith("_percent"):
            return "%"
        if key.endswith("_ticks"):
            return "ticks"
        return None

    @staticmethod
    def _validation_rule_for(key: str) -> str:
        if key == "local_server_port":
            return "Integer from 1024 to 65535; requires restart."
        if key == "selected_lots":
            return "Integer >= 1 and <= maximum configured lot limit."
        if key in {"paper_initial_balance", "backtest_initial_balance"}:
            return "Numeric value greater than zero."
        if key == "broker_execution_mode":
            return "REAL_ENABLED is not available in the general broker adapter in Phase 12."
        return "Type, enum, range, dependency, and safety guard validation."

    @staticmethod
    def _capabilities_for(key: str) -> list[str]:
        capabilities: list[str] = []
        if "order" in key or "broker" in key:
            capabilities.append("broker_execution")
        if "paper" in key:
            capabilities.append("paper_trading")
        if "backtest" in key:
            capabilities.append("backtesting")
        if "websocket" in key or "market_data" in key:
            capabilities.append("market_data")
        if "secret" in key or "token" in key or "api_" in key:
            capabilities.append("credential_safety")
        return capabilities or ["application"]

    @staticmethod
    def _safe_default_for(key: str, default: Any, danger: DangerLevel) -> str:
        if danger in {DangerLevel.DANGEROUS, DangerLevel.CRITICAL}:
            return "Safe default prevents unsafe broker, data, or secret exposure behavior."
        return f"Default `{default}` preserves the existing safe Phase 12 application behavior."
