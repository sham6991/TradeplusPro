# Market Regime Classifier

Phase 7 supports trend up/down, range, chop, compression, breakout, breakdown, gap-and-go,
gap-fade, trap, and unknown regimes. Classification uses closed canonical candles, opening-range
acceptance, gap behavior, structure consistency, range expansion/compression, and wickiness.

Breakout/breakdown can activate continuation playbooks. Trend regimes remain watch-only until a
controlled pullback. Range/chop confidence is capped below READY. A failed break is classified as
a trap and blocks the directional playbook.

