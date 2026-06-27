# Market Confidence Caps

Raw confidence combines playbook quality, bias strength, gap behavior, breadth, sector alignment,
volatility, and data quality. Final confidence is always `min(raw confidence, every active cap)`.

Caps apply to replay, weak candle/data quality, range/chop, opening/closing volatility, event
risk, expiry/theta, traps, no-chase, weak breadth, sector/Bank Nifty conflict, erratic volatility,
and trading directly into a nearby key level. Therefore a strong raw score can still produce
WATCH or WAIT rather than READY. Every decision exposes the score breakdown and cap reasons.

