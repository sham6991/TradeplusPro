"""Clean schema errors suitable for API responses."""


class SchemaEngineError(ValueError):
    """Base exception for invalid schema requests."""


class MappingBlockedError(SchemaEngineError):
    """Raised when a mapping cannot be applied safely."""
