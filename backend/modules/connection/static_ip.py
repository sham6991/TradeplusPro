"""Static-IP readiness is advisory and never unlocks Phase 3 real orders."""

from backend.contracts.connection import StaticIpStatus


class StaticIpReadiness:
    def __init__(self, *, required: bool, manually_confirmed: bool) -> None:
        self.required = required
        self.manually_confirmed = manually_confirmed

    def status(self) -> StaticIpStatus:
        if self.manually_confirmed:
            return StaticIpStatus.STATIC_IP_VERIFIED
        if self.required:
            return StaticIpStatus.STATIC_IP_REQUIRED_FOR_REAL_ORDERS
        return StaticIpStatus.STATIC_IP_UNKNOWN
