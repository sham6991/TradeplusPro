import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from backend.contracts.instruments import InstrumentMasterStatusValue
from backend.modules.connection.exceptions import ConnectionUnavailableError
from backend.modules.connection.instruments import InstrumentMasterService
from tests.phase3_helpers import connect_fake, fake_manager


def test_instrument_refresh_requires_session_and_fake_success(tmp_path: Path) -> None:
    manager = fake_manager(tmp_path)
    assert manager.instruments.status().status is InstrumentMasterStatusValue.NOT_LOADED
    with pytest.raises(ConnectionUnavailableError):
        manager.refresh_instruments()

    connect_fake(manager)
    status = manager.refresh_instruments()
    assert status.status is InstrumentMasterStatusValue.LOADED_FRESH
    assert status.row_count == 3
    assert status.nfo_available is True
    option = manager.lookup_instrument_by_symbol("NIFTY26JUN25000CE")
    assert option is not None
    assert option.tick_size == 0.05
    assert option.lot_size == 75
    assert manager.lookup_instrument_by_token(1002) == option
    assert manager.lookup_instrument_by_symbol("MISSING") is None


def test_instrument_cache_load_and_stale_status(tmp_path: Path) -> None:
    manager = fake_manager(tmp_path)
    connect_fake(manager)
    manager.refresh_instruments()
    cache_path = manager.instruments.cache_path
    payload = json.loads(cache_path.read_text(encoding="utf-8"))
    payload["fetched_at"] = (datetime.now(UTC) - timedelta(days=2)).isoformat()
    cache_path.write_text(json.dumps(payload), encoding="utf-8")

    loaded = InstrumentMasterService(cache_path.parent)
    assert loaded.status().status is InstrumentMasterStatusValue.LOADED_STALE
    assert loaded.lookup_symbol("NIFTY26JUN25000PE") is not None
