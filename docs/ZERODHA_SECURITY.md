# Zerodha Security

- API secrets and access tokens are backend-only and never appear in API responses or callback
  HTML.
- Credential persistence is opt-in. Saved credentials and sessions use Windows DPAPI
  current-user encryption in `config/*.local.bin`.
- Memory-only is the default. Logout clears the token; credential deletion clears both encrypted
  files.
- API keys are masked for display. Sensitive dictionary keys such as `api_secret`,
  `access_token`, `request_token`, `public_token`, `checksum`, `authorization`, `password`,
  `secret`, and `token` are recursively redacted.
- Audit events reject unredacted sensitive values. Callback query data is redacted before audit.
- Local credential, session, instrument-cache, and connection-log paths are ignored by Git.
- The settings registry contains credential-vault placeholders, never credential values.
- Unencrypted storage and frontend secret exposure are hard-locked off by settings validation.

DPAPI data is tied to the current Windows account and machine context. It is not a shared secret
manager or backup mechanism. If the encrypted file cannot be decrypted, the manager enters a safe
error state and requires credentials again.
