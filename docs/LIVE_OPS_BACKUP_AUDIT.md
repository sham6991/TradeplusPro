# Phase 13 Backup, Restore Preview, and Audit Integrity

Backups are manifest-style local snapshots for operations recovery. They exclude API secrets,
access tokens, request tokens, enctokens, checksums, and authorization headers.

Restore is preview-only in Phase 13. No endpoint applies a backup.

Audit integrity checks block real arming when required checklist records, protective SL records, or
audit write confirmations are missing.
