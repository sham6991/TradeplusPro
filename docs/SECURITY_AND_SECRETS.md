# Security and Secrets

- Commit `.env.example` only; never commit a real `.env`.
- Phase 1 does not need or accept Zerodha credentials.
- Never log, display, serialize into reports, or commit API secrets, access tokens, request tokens,
  checksums, session cookies, or user credentials.
- Mask credentials in every future UI and diagnostic view.
- Keep browser code away from API secrets and token exchange.
- Prefer OS-protected or encrypted local storage in the future; document its threat model first.
- `data/secrets/` and `config/*.enc` are ignored, but ignore rules do not make plaintext safe.
- Debug logging for broker SDKs must remain off around authenticated requests.
- Secret rotation and session invalidation must be auditable.

If a credential is accidentally exposed, revoke/rotate it first, then remove it from files and Git
history with an explicitly reviewed cleanup procedure.
