# Paper SL-Limit Simulation

For a long option, the protective order is `SELL SL`: `trigger_price` activates the order and
`price` is the actual sell limit. Crossing the trigger does not guarantee execution.

After trigger, the simulator checks bid depth at or above the limit. If price moves below the
limit without executable liquidity, the order becomes `PAPER_SL_LIMIT_MISSED`, the trade enters
`SL_RECOVERY_MODE`, and both events remain in the ledger/readiness report. The simulator never
pretends a stop filled perfectly.
