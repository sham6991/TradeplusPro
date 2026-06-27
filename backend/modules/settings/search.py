"""Settings search service."""

from __future__ import annotations

from backend.contracts.settings import SettingsRegistryEntry, SettingsSearchResult
from backend.core.enums import DangerLevel


class SettingsSearchService:
    def search(
        self,
        entries: list[SettingsRegistryEntry],
        query: str,
        *,
        include_dangerous: bool = False,
    ) -> SettingsSearchResult:
        q = query.strip().lower()
        results: list[SettingsRegistryEntry] = []
        hidden = 0
        for entry in entries:
            haystack = " ".join(
                [
                    entry.setting_key,
                    entry.display_name,
                    entry.description,
                    entry.tooltip,
                    str(entry.category),
                ]
            ).lower()
            if q and q not in haystack:
                continue
            dangerous = entry.danger_level in {DangerLevel.DANGEROUS, DangerLevel.CRITICAL}
            if dangerous and not include_dangerous:
                hidden += 1
                continue
            results.append(entry)
        return SettingsSearchResult(
            query=query,
            results=results,
            total=len(results),
            dangerous_hidden_count=hidden,
        )
