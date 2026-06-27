# Paper API

All endpoints are under `/api/paper` and every response says PAPER-only.

- `GET /status`, `/account`, `/session`, `/ledger`, `/orders`, `/trades`
- `POST /account/reset`, `/session/close`
- `POST /orders/submit`, `/orders/modify`, `/orders/cancel`, `/orders/process`
- `POST /simulate/fill-check`
- `POST /replay/start`, `/replay/stop`
- `POST /stress-test/run`, `/reports/export`
- `GET /reports/summary`, `/real-readiness`

Example reset:

```json
{"initial_balance": 100000, "reason": "New paper session", "confirmation": true}
```

An entry must explicitly identify the NFO instrument token/tradingsymbol, CE/PE side, quantity,
BUY LIMIT price, and protective SL trigger/limit. Invalid lot, tick, expiry, balance, data, or
side is stored as a rejected paper order. No endpoint calls or unlocks the real broker.
