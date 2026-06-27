# Broker Execution Engine

Phase 9 implements Module 3: it consumes an explicit Module 2 instruction and user-selected
CE/PE contract, builds a broker-shaped intent/request, runs safety checks, and records lifecycle
state. Module 2 decides what should happen; Module 3 validates how it could be executed.

Development defaults to `DRY_RUN`; tests may use `FAKE_BROKER`. The real adapter is present only
as a locked boundary and every place/modify/cancel attempt returns
`REAL_TRADING_LOCKED_PHASE_9`. It does not call Kite order-write methods.

An accepted request or `order_id` means only that an OMS/adapter acknowledged a request. A trade
fill requires broker order/trade state and a positive confirmed `filled_quantity`. The trade is
not active until that quantity has a confirmed protective SL.

Module 3 must not select strikes, replace the chosen contract, bypass Module 1/2/data/session
gates, fabricate quote/depth fields, expose secrets, or use MARKET, SL-M, MIS, CO, or BO.
