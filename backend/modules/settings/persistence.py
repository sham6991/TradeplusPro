"""Settings persistence policy for this release."""


class SettingsPersistence:
    """Settings are intentionally kept in memory unless a durable store is configured."""

    durable_enabled = False
