"""Backend-only credential and session storage."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

from backend.contracts.connection import (
    CredentialStatus,
    CredentialStorageStatus,
)
from backend.core.masking import mask_api_key
from backend.core.security import EncryptedJsonStore
from backend.core.time_utils import utc_now


class CredentialVault:
    def __init__(
        self,
        credential_store: EncryptedJsonStore,
        session_store: EncryptedJsonStore,
    ) -> None:
        self.credential_store = credential_store
        self.session_store = session_store
        self.api_key: str | None = None
        self.api_secret: str | None = None
        self.access_token: str | None = None
        self.public_token: str | None = None
        self.updated_at: datetime | None = None
        self.persisted = False

    def load(self) -> None:
        credentials = self.credential_store.load()
        if credentials:
            self.api_key = str(credentials["api_key"])
            self.api_secret = str(credentials["api_secret"])
            self.persisted = True
            self.updated_at = self._parse_datetime(credentials.get("updated_at"))
        session = self.session_store.load()
        if session and self.api_key and session.get("api_key") == self.api_key:
            self.access_token = str(session["access_token"])
            public_token = session.get("public_token")
            self.public_token = str(public_token) if public_token else None

    def save_credentials(self, api_key: str, api_secret: str, *, persist: bool) -> None:
        self.api_key = api_key.strip()
        self.api_secret = api_secret.strip()
        self.updated_at = utc_now()
        self.persisted = persist
        if persist:
            self.credential_store.save(
                {
                    "api_key": self.api_key,
                    "api_secret": self.api_secret,
                    "updated_at": self.updated_at.isoformat(),
                }
            )
        else:
            self.credential_store.clear()

    def save_session(self, access_token: str, public_token: str | None) -> None:
        if not self.api_key:
            raise ValueError("Cannot save session without API key")
        self.access_token = access_token
        self.public_token = public_token
        if self.persisted:
            self.session_store.save(
                {
                    "api_key": self.api_key,
                    "access_token": access_token,
                    "public_token": public_token,
                    "updated_at": utc_now().isoformat(),
                }
            )
        else:
            self.session_store.clear()

    def clear_session(self) -> None:
        self.access_token = None
        self.public_token = None
        self.session_store.clear()

    def clear_credentials(self) -> None:
        self.clear_session()
        self.api_key = None
        self.api_secret = None
        self.updated_at = None
        self.persisted = False
        self.credential_store.clear()

    def status(self) -> CredentialStatus:
        configured = bool(self.api_key and self.api_secret)
        return CredentialStatus(
            configured=configured,
            api_key_masked=mask_api_key(self.api_key or "") or None,
            api_secret_saved=bool(self.api_secret),
            credentials_storage=(
                CredentialStorageStatus.ENCRYPTED_LOCAL
                if self.persisted
                else CredentialStorageStatus.MEMORY_ONLY
                if configured
                else CredentialStorageStatus.NOT_SAVED
            ),
            last_updated_at=self.updated_at,
            warning=(
                "Credentials are encrypted with Windows DPAPI and bound to this user."
                if self.persisted
                else "Credentials are held in memory only."
                if configured
                else None
            ),
        )

    @staticmethod
    def _parse_datetime(value: Any) -> datetime | None:
        if not value:
            return None
        return datetime.fromisoformat(str(value))


def credential_paths(project_root: Path) -> tuple[Path, Path]:
    return (
        project_root / "config" / "zerodha_credentials.local.bin",
        project_root / "config" / "zerodha_session.local.bin",
    )
