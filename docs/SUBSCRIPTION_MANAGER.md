# Subscription Manager

Subscriptions are explicit token/symbol records with a role and `ltp`, `quote`, or `full` mode.
Selected CE/PE and active-trade options default to full; Nifty futures/spot and Bank Nifty default
to quote. No option-chain scan or random strike selection exists.

The registry tracks pending, subscribed, mode-set, active, stale, failed, unsubscribed, and blocked
states. Reconnect marks every record pending; readiness resumes only after fresh ticks. The
active-trade token lock is a data-side foundation and cannot be removed unless a future broker
state confirms no active trade.
