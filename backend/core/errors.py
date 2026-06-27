"""Application-level errors for locked architecture boundaries."""


class TradeplusProError(Exception):
    """Base application error."""


class PhaseLockedError(TradeplusProError):
    """Raised when a later-phase capability is requested."""
