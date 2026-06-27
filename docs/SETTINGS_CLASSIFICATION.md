# Settings Classification

Phase 10 classifies settings as:

- `ESSENTIAL`: first-setup inputs such as API credential metadata, selected lots, trade mode, paper
  balance, backtest balance, and local server port.
- `IMPORTANT`: normal operating controls shown in standard settings.
- `ADVANCED`: technical thresholds, latency/queue limits, confidence caps, assumptions, and
  broker modification limits.
- `DANGEROUS`: real-money toggles, bypass flags, secret exposure flags, market/SL-M/MIS/CO/BO
  toggles, and safety-disable flags.

Dangerous settings are hidden by default, require expert mode to view, require the confirmation
phrase `CONFIRM_DANGEROUS_SETTING`, and many remain phase-locked in Phase 10.
