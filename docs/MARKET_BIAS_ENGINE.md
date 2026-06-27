# Market Bias Engine

Bias is `CE`, `PE`, `NEUTRAL`, or `CONFLICTED`, with none/weak/moderate/strong strength. Evidence
includes regime, higher-high/higher-low or lower-high/lower-low structure, VWAP location, accepted
gaps, breadth, sectors, and Bank Nifty alignment.

A strong directional bias is locked. An unconfirmed opposite signal becomes `CONFLICTED` instead
of flipping direction. Market close or detected trap invalidates the lock. WATCH permissions age
and READY permissions expire using configured time limits, returning the engine to `WAIT`.

