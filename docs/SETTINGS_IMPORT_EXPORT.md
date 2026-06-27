# Settings Import and Export

Exports contain governed non-secret settings and, optionally, profiles. Secrets are excluded by
default and are represented in `excluded_secret_keys`.

Import is two-step:

1. Preview diffs and blockers.
2. Apply only after validation passes.

Secret keys in imports are preserved by default. Dangerous enables, real-mode unlock attempts, and
unsafe bypasses are blocked during preview and application.
