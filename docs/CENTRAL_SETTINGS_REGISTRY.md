# Central Settings Registry

The registry is built by `backend/modules/settings/registry.py` from `app.settings.Settings` plus
virtual phase-lock keys and credential metadata.

Each setting has:

- key, display name, module owner, category, subcategory
- description, tooltip, safe-default reason
- default/current value, value type, enum/range/unit metadata
- mode visibility and basic/advanced/expert visibility
- danger level, setting level, confirmation/restart/reconnect/no-active-trade requirements
- validation/dependency rules, affected modules/capabilities
- audit metadata, sensitivity, export/import flags, phase/deprecation metadata

Secret keys such as `api_secret`, `access_token`, `request_token`, `enctoken`, and checksums are
represented as metadata only. Their values are masked and excluded from exports by default.

Duplicate prevention is handled by `DuplicateSettingsDetector`, which catches exact duplicates and
known alias groups such as `allow_market_order` versus `allow_market_orders`.
