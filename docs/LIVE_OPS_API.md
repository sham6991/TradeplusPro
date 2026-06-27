# Phase 13 Live Operations API

All routes are local backend routes under `/api/live-ops`. They return `ApiResponse` and exclude
secrets.

- `GET /api/live-ops/status`
- `POST /api/live-ops/day-start/run`
- `GET /api/live-ops/day-start/latest`
- `POST /api/live-ops/pre-market/run`
- `GET /api/live-ops/pre-market/latest`
- `GET /api/live-ops/session-monitor`
- `GET /api/live-ops/broker-latency`
- `GET /api/live-ops/rate-limits`
- `GET /api/live-ops/websocket-health`
- `GET /api/live-ops/order-update-health`
- `GET /api/live-ops/system-health`
- `GET /api/live-ops/clock-drift`
- `GET /api/live-ops/network-health`
- `GET /api/live-ops/heartbeat`
- `GET /api/live-ops/incidents`
- `POST /api/live-ops/lockdown`
- `POST /api/live-ops/restart-recovery/validate`
- `GET /api/live-ops/restart-recovery/latest`
- `POST /api/live-ops/eod/reconcile`
- `GET /api/live-ops/eod/latest`
- `POST /api/live-ops/reports/finalize`
- `POST /api/live-ops/backup/create`
- `POST /api/live-ops/backup/restore-preview`
- `POST /api/live-ops/audit/integrity-check`
- `POST /api/live-ops/chaos/run`
- `GET /api/live-ops/chaos/drills`
- `POST /api/live-ops/mock-live-day/run`
- `GET /api/live-ops/production-readiness`

The POST endpoints accept an optional deterministic scenario body for tests/mock drills. These
scenarios never send broker orders.
