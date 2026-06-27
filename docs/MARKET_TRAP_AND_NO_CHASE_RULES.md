# Trap and No-Chase Rules

Phase 7 detects closed-candle failed OR breakouts/breakdowns and rejected gap traps. A wick beyond
a level is not confirmation; a close back inside marks trap risk and blocks READY.

The no-chase engine measures the recent same-direction impulse, distance from VWAP and known
levels, and whether a pullback occurred. An extended move becomes WATCH-only, caps confidence,
and explicitly asks for a pullback/retest. Liquidity-sweep and VWAP-trap labels are reserved for
future evidence-rich refinement; Phase 7 does not invent them from missing data.

