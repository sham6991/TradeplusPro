"""Windows DPAPI protection for local backend-only secrets."""

from __future__ import annotations

import ctypes
import json
import sys
from ctypes import wintypes
from pathlib import Path
from typing import Any, Protocol

from backend.core.filesystem import ensure_private_parent


class SecretProtector(Protocol):
    @property
    def name(self) -> str: ...

    def protect(self, value: bytes) -> bytes: ...

    def unprotect(self, value: bytes) -> bytes: ...


class _DataBlob(ctypes.Structure):
    _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_byte))]


class WindowsDpapiProtector:
    """Encrypts data for the current Windows user via CryptProtectData."""

    @property
    def name(self) -> str:
        return "WINDOWS_DPAPI_CURRENT_USER"

    def protect(self, value: bytes) -> bytes:
        return self._crypt(value, decrypt=False)

    def unprotect(self, value: bytes) -> bytes:
        return self._crypt(value, decrypt=True)

    @staticmethod
    def _crypt(value: bytes, *, decrypt: bool) -> bytes:
        if sys.platform != "win32":
            raise RuntimeError("Windows DPAPI is unavailable on this platform")
        buffer = ctypes.create_string_buffer(value)
        source = _DataBlob(len(value), ctypes.cast(buffer, ctypes.POINTER(ctypes.c_byte)))
        output = _DataBlob()
        crypt32 = ctypes.windll.crypt32
        kernel32 = ctypes.windll.kernel32
        if decrypt:
            ok = crypt32.CryptUnprotectData(
                ctypes.byref(source), None, None, None, None, 0, ctypes.byref(output)
            )
        else:
            ok = crypt32.CryptProtectData(
                ctypes.byref(source), "Tradeplus Pro", None, None, None, 0, ctypes.byref(output)
            )
        if not ok:
            raise OSError("Windows DPAPI operation failed")
        try:
            return ctypes.string_at(output.pbData, output.cbData)
        finally:
            kernel32.LocalFree(output.pbData)


class PassthroughTestProtector:
    """Explicit test-only protector; never selected by production settings."""

    @property
    def name(self) -> str:
        return "TEST_ONLY"

    def protect(self, value: bytes) -> bytes:
        return value

    def unprotect(self, value: bytes) -> bytes:
        return value


class EncryptedJsonStore:
    def __init__(self, path: Path, protector: SecretProtector) -> None:
        self.path = path
        self.protector = protector

    def save(self, payload: dict[str, Any]) -> None:
        ensure_private_parent(self.path)
        serialized = json.dumps(payload, separators=(",", ":"), default=str).encode("utf-8")
        self.path.write_bytes(self.protector.protect(serialized))

    def load(self) -> dict[str, Any] | None:
        if not self.path.exists():
            return None
        raw = self.protector.unprotect(self.path.read_bytes())
        loaded = json.loads(raw.decode("utf-8"))
        if not isinstance(loaded, dict):
            raise ValueError("Encrypted store payload must be an object")
        return loaded

    def clear(self) -> None:
        if self.path.exists():
            self.path.unlink()
