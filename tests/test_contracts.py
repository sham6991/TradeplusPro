from app.contracts import CanonicalInstrument, CanonicalTick


def test_instrument_uses_stable_exchange_symbol_identity() -> None:
    instrument = CanonicalInstrument(
        exchange="NFO",
        segment="NFO-OPT",
        tradingsymbol="NIFTY26JUN25000CE",
        instrument_type="CE",
        lot_size=75,
        tick_size=0.05,
    )
    assert instrument.instrument_key == "NFO:NIFTY26JUN25000CE"
    assert instrument.instrument_token is None


def test_tick_does_not_fabricate_missing_market_data() -> None:
    tick = CanonicalTick(exchange="NFO", tradingsymbol="NIFTY26JUN25000CE")
    assert tick.last_price is None
    assert tick.exchange_timestamp is None
    assert tick.depth is None
