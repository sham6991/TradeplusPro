"""Daily cached canonical instrument master."""

from __future__ import annotations

import hashlib
import json
from datetime import date, datetime
from pathlib import Path
from typing import Any

from backend.contracts.instruments import (
    InstrumentMasterStatus,
    InstrumentMasterStatusValue,
)
from backend.contracts.market_data import CanonicalInstrument
from backend.core.filesystem import ensure_private_parent
from backend.core.time_utils import utc_now


class InstrumentMasterService:
    def __init__(self, cache_folder: Path) -> None:
        self.cache_folder = cache_folder
        self.cache_path = cache_folder / "zerodha_instruments.json"
        self._by_symbol: dict[str, CanonicalInstrument] = {}
        self._by_token: dict[int, CanonicalInstrument] = {}
        self._status = InstrumentMasterStatus(cache_path=str(self.cache_path))
        self.load_cache()

    def status(self) -> InstrumentMasterStatus:
        return self._status

    def replace(self, rows: list[dict[str, Any]]) -> InstrumentMasterStatus:
        instruments = [self._normalize(row) for row in rows]
        if not instruments:
            self._status = self._status.model_copy(
                update={
                    "status": InstrumentMasterStatusValue.INVALID,
                    "message": "Instrument response was empty.",
                }
            )
            return self._status
        self._index(instruments)
        fetched_at = utc_now()
        payload = {
            "fetched_at": fetched_at.isoformat(),
            "instruments": [item.model_dump(mode="json") for item in instruments],
        }
        encoded = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ensure_private_parent(self.cache_path)
        self.cache_path.write_bytes(encoded)
        self._status = self._build_status(
            instruments,
            fetched_at,
            hashlib.sha256(encoded).hexdigest(),
            fresh=True,
        )
        return self._status

    def load_cache(self) -> InstrumentMasterStatus:
        if not self.cache_path.exists():
            return self._status
        try:
            encoded = self.cache_path.read_bytes()
            payload = json.loads(encoded.decode("utf-8"))
            fetched_at = datetime.fromisoformat(payload["fetched_at"])
            instruments = [
                CanonicalInstrument.model_validate(row) for row in payload["instruments"]
            ]
            self._index(instruments)
            fresh = fetched_at.astimezone().date() == datetime.now().astimezone().date()
            self._status = self._build_status(
                instruments,
                fetched_at,
                hashlib.sha256(encoded).hexdigest(),
                fresh=fresh,
            )
        except (KeyError, TypeError, ValueError, json.JSONDecodeError) as error:
            self._status = self._status.model_copy(
                update={
                    "status": InstrumentMasterStatusValue.INVALID,
                    "message": f"Instrument cache is invalid: {type(error).__name__}",
                }
            )
        return self._status

    def mark_loading(self) -> None:
        self._status = self._status.model_copy(
            update={
                "status": InstrumentMasterStatusValue.LOADING,
                "message": "Instrument master refresh in progress.",
            }
        )

    def mark_failed(self, message: str) -> None:
        self._status = self._status.model_copy(
            update={"status": InstrumentMasterStatusValue.FAILED, "message": message}
        )

    def lookup_symbol(self, tradingsymbol: str) -> CanonicalInstrument | None:
        return self._by_symbol.get(tradingsymbol.upper())

    def lookup_token(self, instrument_token: int) -> CanonicalInstrument | None:
        return self._by_token.get(instrument_token)

    def _index(self, instruments: list[CanonicalInstrument]) -> None:
        self._by_symbol = {item.tradingsymbol.upper(): item for item in instruments}
        self._by_token = {
            item.instrument_token: item for item in instruments if item.instrument_token is not None
        }

    def _build_status(
        self,
        instruments: list[CanonicalInstrument],
        fetched_at: datetime,
        checksum: str,
        *,
        fresh: bool,
    ) -> InstrumentMasterStatus:
        exchanges = sorted({item.exchange for item in instruments})
        return InstrumentMasterStatus(
            status=(
                InstrumentMasterStatusValue.LOADED_FRESH
                if fresh
                else InstrumentMasterStatusValue.LOADED_STALE
            ),
            cache_path=str(self.cache_path),
            fetched_at=fetched_at,
            row_count=len(instruments),
            checksum=checksum,
            exchanges=exchanges,
            nfo_available="NFO" in exchanges,
            fresh=fresh,
            message="Instrument master loaded from daily cache.",
        )

    @staticmethod
    def _normalize(row: dict[str, Any]) -> CanonicalInstrument:
        expiry_value = row.get("expiry")
        expiry: date | None
        if isinstance(expiry_value, date):
            expiry = expiry_value
        elif expiry_value:
            expiry = date.fromisoformat(str(expiry_value)[:10])
        else:
            expiry = None
        return CanonicalInstrument(
            instrument_token=int(row["instrument_token"]),
            exchange_token=int(row["exchange_token"]) if row.get("exchange_token") else None,
            tradingsymbol=str(row["tradingsymbol"]),
            name=str(row.get("name") or "") or None,
            last_price=float(row.get("last_price") or 0),
            expiry=expiry,
            strike=float(row.get("strike") or 0),
            tick_size=float(row["tick_size"]),
            lot_size=int(row["lot_size"]),
            instrument_type=str(row.get("instrument_type") or "") or None,
            segment=str(row.get("segment") or "") or None,
            exchange=str(row["exchange"]),
            is_active=not bool(expiry and expiry < date.today()),
            is_expired=bool(expiry and expiry < date.today()),
            days_to_expiry=(expiry - date.today()).days if expiry else None,
            source="ZERODHA_INSTRUMENT_MASTER",
            instrument_master_date=date.today(),
        )
