# Trade Strategy API

All routes use the existing `ApiResponse` envelope and `/api/trade-strategy` prefix.

- GET: `status`, `decision`, `thesis`, `entry`, `mode-suitability`, `trade-quality`,
  `sl-target-plan`, `time-stop`, `premium-response`, `exit`, `sl-phase`, `mfe-mae`, `reentry`,
  and `risk-state`.
- POST: `evaluate`, `evaluate-sample`, `manage-active-trade`, and `post-trade-review`.

A valid CE response includes a side-specific thesis, READY state, controlled LIMIT instruction,
protective SL plan, target/R:R, and `executed=false`. A blocked response exposes every hard block.
A premium warning recommends protection; a hard exit carries priority/urgency and an unexecuted
exit instruction.
