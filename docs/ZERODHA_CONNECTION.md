# Zerodha Connection

Module 7 is the sole owner of Kite credentials, login state, REST/ticker client construction,
session validation, permissions, static-IP readiness, and the instrument master. Routes and other
modules use the application `ServiceContainer`; they never instantiate `KiteConnect` or
`KiteTicker`.

## Login flow

1. `POST /api/connection/credentials` accepts an API key and secret. By default they remain only
   in backend memory. When `save_credentials=true`, Windows DPAPI encrypts them for the current
   Windows user.
2. `POST /api/connection/login-url` creates a random, ten-minute CSRF state and returns a Zerodha
   login URL. The API secret is never placed in the URL.
3. Zerodha redirects to `http://127.0.0.1:8000/kite/callback`. The backend validates state,
   captures the short-lived one-time `request_token`, exchanges it immediately, and clears it.
4. The manager creates central REST and ticker client objects. It does not connect the ticker.
5. Profile retrieval validates the session and stores only a masked profile.

The normal access token expires around 6 AM the following day. A failed profile request clears
the local session and revokes Zerodha-dependent permissions. Logout attempts official token
invalidation and always clears local session state.

Configure the exact callback URL in the Zerodha developer console:

`http://127.0.0.1:8000/kite/callback`

Real orders, paper execution, WebSocket connection/subscription, strategies, and full backtesting
remain locked in Phase 3.
