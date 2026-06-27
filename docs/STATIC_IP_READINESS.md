# Static IP Readiness

Statuses are `STATIC_IP_VERIFIED`, `STATIC_IP_NOT_CONFIGURED`, `STATIC_IP_UNKNOWN`, and
`STATIC_IP_REQUIRED_FOR_REAL_ORDERS`.

The local application cannot prove what IP is registered in the Zerodha developer console. The
manual-confirmation setting is therefore advisory metadata only; it is not an execution unlock.
`expected_static_ip` can document an expected address but does not weaken any safety gate.

Phase 3 defaults to requiring static-IP readiness for future real orders. Real orders remain
unconditionally locked regardless of status or manual confirmation.
