"""Secret masking and recursive redaction."""

from typing import Any

SENSITIVE_KEYS = {
    "api_secret",
    "access_token",
    "request_token",
    "public_token",
    "checksum",
    "authorization",
    "token",
    "password",
    "secret",
    "enctoken",
    "refresh_token",
}


def mask_secret(value: str, visible_start: int = 4, visible_end: int = 4) -> str:
    if not value:
        return ""
    if len(value) <= visible_start + visible_end:
        return "*" * len(value)
    return f"{value[:visible_start]}{'*' * 8}{value[-visible_end:]}"


def mask_api_key(api_key: str) -> str:
    return mask_secret(api_key, visible_start=3, visible_end=3)


def redact_sensitive_dict(payload: dict[str, Any]) -> dict[str, Any]:
    redacted: dict[str, Any] = {}
    for key, value in payload.items():
        lowered = key.casefold()
        if lowered in SENSITIVE_KEYS or any(marker in lowered for marker in SENSITIVE_KEYS):
            redacted[key] = "[REDACTED]"
        elif isinstance(value, dict):
            redacted[key] = redact_sensitive_dict(value)
        elif isinstance(value, list):
            redacted[key] = [
                redact_sensitive_dict(item) if isinstance(item, dict) else item for item in value
            ]
        else:
            redacted[key] = value
    return redacted
