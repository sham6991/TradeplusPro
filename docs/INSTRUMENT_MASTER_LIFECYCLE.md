# Instrument Master Lifecycle

The manager loads `data/instruments/zerodha_instruments.json` at startup when present. A cache
fetched on the current local date is `LOADED_FRESH`; an older valid cache is `LOADED_STALE`.
Invalid and failed caches are retained as diagnostic state rather than silently treated as valid.

`POST /api/connection/instruments/refresh` requires a validated Zerodha session. It fetches through
the central adapter, normalizes each row into `CanonicalInstrument`, writes one daily cache, and
records row count, SHA-256 checksum, exchanges, NFO availability, and fetch time. It is never
fetched on lookup requests.

Lookup is available by case-insensitive `tradingsymbol` and by `instrument_token`. Stored fields
include exchange token, symbol, expiry, strike, tick size, lot size, instrument type, segment, and
exchange. Exchange plus trading symbol is the durable quote identity; derivative instrument
tokens can be reused after expiry.

Missing or stale metadata blocks future paper/real readiness. Uploaded CSV schema preparation may
still proceed, with downstream lot/tick-size checks remaining mandatory.
