# Broker Order Policy

Allowed Phase 9 shapes:

- Entry: NFO BUY LIMIT, NRML, regular, DAY.
- Protective stop: NFO SELL SL, NRML, regular, DAY; price and trigger are required and the
  sell-limit price must be below its trigger.
- Target, strategy, emergency-foundation, and square-off exit: NFO SELL LIMIT.

MARKET, SL-M, MIS, CO, BO, AMO, iceberg, basket, multi-leg, non-regular variety, and non-NRML
orders are blocked. Urgent exits remain controlled aggressive SELL LIMIT plans. Prices and
triggers are rounded to the instrument-master tick size; quantity must be an official lot-size
multiple.
