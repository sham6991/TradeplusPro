# Market Behaviour API

All responses use `ApiResponse` and are labelled `PERMISSION ONLY`.

- `GET /api/market-behaviour/status`
- `GET /api/market-behaviour/decision`
- `POST /api/market-behaviour/evaluate`
- `POST /api/market-behaviour/evaluate-sample` (development/test only)
- `GET /api/market-behaviour/reasoning`
- `GET /api/market-behaviour/context`
- `GET /api/market-behaviour/playbooks`
- `GET /api/market-behaviour/regime`
- `GET /api/market-behaviour/bias`
- `GET /api/market-behaviour/filters`

Typical outcomes are `NO_TRADE` with block reasons, `WATCH_CE` with missing confirmations/caps,
or `READY_PE` with an active playbook and Module 2 confirmation requirements. No endpoint accepts
an order intent or returns an entry, stop, target, quantity, broker order ID, or paper order ID.

