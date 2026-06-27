"""Explicit application lifecycle around the single service container."""

from app.settings import Settings
from backend.core.service_container import ServiceContainer


class AppContext:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.services = ServiceContainer(settings)
        self.started = False

    def startup(self) -> None:
        self.started = True
        self.services.audit_service.record_event(
            module="core",
            event_type="APPLICATION_STARTED",
            message="Phase 14 release candidate started with real trading locked by default.",
        )

    def shutdown(self) -> None:
        self.services.market_data_service.shutdown()
        self.services.audit_service.record_event(
            module="core",
            event_type="APPLICATION_STOPPED",
            message="Phase 14 release candidate stopped.",
        )
        self.started = False
