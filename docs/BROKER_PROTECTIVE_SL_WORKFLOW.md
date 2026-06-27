# Broker Protective SL Workflow

Protection starts only after broker-confirmed filled quantity is known. Acknowledging the entry
does not create an SL. Partial fill protects only that filled quantity; later fills create an
additional protection requirement.

The protective order is SELL SL with tick-aligned limit below trigger. A trigger already crossed
by the selected option LTP is blocked. The trade becomes active only after the fake/broker
adapter acknowledges the SL for the required quantity. Failure enters protection recovery and
triggers the kill switch. An existing protective SL cannot be cancelled without a confirmed
replacement identifier.
