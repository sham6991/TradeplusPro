# Paper Fill Models

- `CONSERVATIVE`: stricter slippage and depth behavior.
- `REALISTIC`: default depth-first fill with normal simulated latency/slippage.
- `OPTIMISTIC`: debugging only and penalized for readiness.

BUY LIMIT consumes ask levels no higher than the limit. SELL LIMIT consumes bid levels no lower
than the limit. Weighted average price uses actual simulated levels and available depth caps the
quantity, so partial fills remain possible.

When depth is absent, optional LTP fallback applies directional slippage, never violates the
limit, and receives `LOW` real-fill confidence. Fresh full-depth fills can be `HIGH`; partial or
weaker depth is `MEDIUM`; stale or unrealistic fills are invalid/unlikely.

Latency is represented deterministically in metadata; tests never sleep.
