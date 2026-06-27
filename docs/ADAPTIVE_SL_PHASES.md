# Adaptive SL Phases

Phases are `INITIAL_RISK`, `TRADE_PROVING`, `RISK_REDUCED`, `BREAKEVEN_ZONE`, `PROFIT_LOCKED`,
`TREND_TRAIL`, and `EXIT_PROTECTION`.

MFE/MAE, current R, premium response, spread, mode, and modification count drive transitions.
Initial/proving phases preserve breathing room. Profit phases progressively protect capital.
Premium failure, giveback, event/time risk, or reversal moves toward exit protection. Every
recommendation remains subject to future Module 3 validation.
