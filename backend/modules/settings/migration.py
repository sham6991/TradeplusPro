"""Settings key migration helpers."""

from backend.modules.settings.defaults import CANONICAL_DUPLICATE_GROUPS


class SettingsMigrationLayer:
    def canonical_key(self, key: str) -> str:
        for canonical, aliases in CANONICAL_DUPLICATE_GROUPS.items():
            if key in aliases:
                return canonical
        return key
