# Settings Audit Log

Every setting change attempt creates an audit event:

- successful setting changes
- blocked validation/dependency/safety changes
- dangerous attempts
- mode switches
- profile loads/saves
- import/export/reset events
- wizard step completion

Events include actor, action, setting key, success flag, masked previous/new values, reason,
message, dangerous flag, and metadata. Secret values are redacted.
