# Settings Governance Engine

Phase 10 implements Module 9: central settings, configuration, and user-input governance.

Module 9 owns what settings exist, how they are displayed, how they are validated, which runtime
dependencies block changes, which values are dangerous, and how settings changes are audited.

It does not read market direction, build trade thesis, place broker orders, simulate fills, run
backtests, connect to Zerodha, or decide CE/PE direction. Those responsibilities remain with their
module owners.

Settings are central because scattered toggles are dangerous in an algo-trading system. A single
registry lets the UI explain each setting, hide dangerous controls by default, validate every
change, preserve secret boundaries, and keep real trading locked.

The full Control Room UI is intentionally not part of Phase 10. Phase 10 exposes backend APIs and
UI-ready data models so Phase 11 can build the richer screen without duplicating validation logic.
