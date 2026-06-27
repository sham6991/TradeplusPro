"""Controlled connection errors."""


class ConnectionUnavailableError(RuntimeError):
    """Requested broker capability is unavailable."""


class CredentialStorageError(RuntimeError):
    """Credential storage failed safely."""


class SessionValidationError(RuntimeError):
    """Session validation failed."""
