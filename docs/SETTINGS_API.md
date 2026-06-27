# Settings API

Main endpoints:

- `GET /api/settings/registry`
- `GET /api/settings`
- `GET /api/settings/all`
- `GET /api/settings/{setting_key}`
- `POST /api/settings/{setting_key}`
- `POST /api/settings/bulk`
- `POST /api/settings/validate`
- `GET /api/settings/mode/{mode}`
- `POST /api/settings/mode/switch`
- `GET /api/settings/review/{mode}`
- `GET /api/settings/search?q=paper`
- `GET /api/settings/audit`
- `POST /api/settings/reset`
- `GET /api/settings/dangerous?expert_mode=true`
- `POST /api/settings/dangerous/{setting_key}`
- `GET /api/settings/export/preview`
- `POST /api/settings/export`
- `POST /api/settings/import/preview`
- `POST /api/settings/import/apply`
- `GET /api/settings/wizard/status`
- `GET /api/settings/wizard/steps`
- `POST /api/settings/wizard/step/{step_id}/complete`
- `POST /api/settings/wizard/select-mode`
- `GET /api/settings/profiles`
- `GET /api/settings/profiles/{profile_id}`
- `POST /api/settings/profiles/{profile_id}/load`
- `POST /api/settings/profiles/save-custom`

Safe update example: `POST /api/settings/local_server_port` with `{"value": 8001}`.

Blocked dangerous update example: `POST /api/settings/dangerous/real_order_execution_enabled`
with `{"value": true, "confirmation": "CONFIRM_DANGEROUS_SETTING"}` returns blocked because real
execution is phase-locked.

All responses use the existing `ApiResponse` envelope and mask secrets.
