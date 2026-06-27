"""Compatibility exports for contracts moved into the Phase 1 backend architecture."""

from backend.contracts import (
    AppStateSnapshot,
    AuditEvent,
    BrokerExecutionState,
    BrokerOrderIntent,
    CanonicalCandle,
    CanonicalInstrument,
    CanonicalOrder,
    CanonicalTick,
    CanonicalTradeResult,
    ConnectionPermissionMatrix,
    DepthLevel,
    MarketBehaviourDecision,
    SettingsRegistryEntry,
    TradeStrategyDecision,
    UiStateSnapshot,
)
from backend.core.enums import AppMode as TradingMode
from backend.core.enums import TradePermission as MarketPermission

__all__ = [
    "AppStateSnapshot",
    "AuditEvent",
    "BrokerExecutionState",
    "BrokerOrderIntent",
    "CanonicalCandle",
    "CanonicalInstrument",
    "CanonicalOrder",
    "CanonicalTick",
    "CanonicalTradeResult",
    "ConnectionPermissionMatrix",
    "DepthLevel",
    "MarketBehaviourDecision",
    "MarketPermission",
    "SettingsRegistryEntry",
    "TradeStrategyDecision",
    "TradingMode",
    "UiStateSnapshot",
]
