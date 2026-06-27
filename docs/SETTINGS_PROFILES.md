# Settings Profiles

Built-in profiles:

- `SAFE_BEGINNER`
- `SCALPING_PAPER`
- `TREND_RIDE_PAPER`
- `SCALPING_REAL_CONSERVATIVE`
- `TREND_RIDE_REAL_CONSERVATIVE`
- `BACKTEST_REALISTIC`
- `BACKTEST_CONSERVATIVE`
- `DEBUG_OPTIMISTIC`

Real conservative profiles keep `real_order_execution_enabled=false` and
`real_order_placement_locked=true`. `DEBUG_OPTIMISTIC` is explicitly not real-ready.

Custom profiles can be saved through the settings API. Profile loads validate values, preserve
secrets by default, and cannot silently enable dangerous phase-locked settings.
