"""Aggregate Phase 5 paper-broker status."""

from pydantic import Field

from backend.contracts.common import ContractModel
from backend.core.enums import ModuleStatus


class PaperBrokerStatus(ContractModel):
    module_status: ModuleStatus = ModuleStatus.READY
    paper_mode_available: bool = True
    paper_account_active: bool = False
    paper_account_session_id: str | None = None
    active_paper_trade: bool = False
    open_order_count: int = 0
    real_broker_calls_allowed: bool = False
    real_trading_enabled: bool = False
    error_locked: bool = False
    warnings: list[str] = Field(default_factory=list)
    message: str = "Phase 5 paper broker is ready; no virtual session has started."
