"""Common immutable contract base and module status payload."""

from pydantic import BaseModel, ConfigDict

from backend.core.enums import ModuleStatus


class ContractModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class ModuleStatusSnapshot(ContractModel):
    module: str
    status: ModuleStatus
    message: str
