# Phase 12 Real Trade Journal and Reports

`RealModeService` keeps an in-memory journal for the controlled unlock session.

Captured events include:

- Risk confirmation result.
- Readiness report id.
- Arm/disarm.
- Gate-tokened entry/protective SL/exit/emergency exit results.
- Reconciliation and incident lockdown events.

Exports through `/api/real-mode/export` exclude secrets and never include API keys, API secrets,
access tokens, request tokens, or authorization headers.
