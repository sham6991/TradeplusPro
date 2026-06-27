"""Controlled Phase 4 market-data errors."""


class MarketDataUnavailableError(RuntimeError):
    """Raised when a requested source or data capability is unavailable."""
