# Event and Expiry Filters

Event risk is explicit/manual in Phase 7. Medium/high risk caps confidence, high risk blocks
READY, and extreme risk produces NO_TRADE. Unknown event-calendar state is disclosed.

Expiry context calculates days to expiry in Asia/Kolkata. Expiry-day option buying receives a
stricter cap; late expiry-day conditions cap confidence further and block READY because theta and
liquidity behavior can dominate otherwise valid index structure.

