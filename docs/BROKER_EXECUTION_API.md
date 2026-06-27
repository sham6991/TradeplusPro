# Broker Execution API

Base path: `/api/broker-execution`.

Read endpoints: `/status`, `/mode`, `/orders`, `/trades`, `/events`, `/checklist/latest`,
`/reconciliation/latest`, `/manual-intervention/status`, and `/kill-switch/status`.

Actions: `/dry-run/{entry|protective-sl|exit}`, `/fake/{entry|protective-sl|exit}`,
`/fake/fill`, `/reconcile`, `/crash-recovery/run`, `/kill-switch/trigger`, and
`/kill-switch/reset`. Real `/real/entry`, `/real/modify`, and `/real/cancel` always return a
locked result with `real_order_sent=false`.

Dry-run/fake workflow bodies use `BrokerWorkflowRequest`: provide a Module 2 decision, explicit
selected contract and selected-option tick, optional trade id/quantity/prices, and no secrets.
Responses use the shared `ApiResponse` envelope. The latest checklist and reconciliation report
expose explicit pass/block reasons.
