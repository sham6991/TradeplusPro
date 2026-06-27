"""Duplicate setting key and alias detection."""

from __future__ import annotations

from collections import Counter

from backend.contracts.settings import DuplicateSettingsReport, SettingsRegistryEntry
from backend.core.enums import DangerLevel
from backend.modules.settings.defaults import CANONICAL_DUPLICATE_GROUPS, PHASE_LOCKED_TRUE_KEYS


class DuplicateSettingsDetector:
    def detect(self, entries: list[SettingsRegistryEntry]) -> list[DuplicateSettingsReport]:
        reports: list[DuplicateSettingsReport] = []
        keys = [entry.setting_key for entry in entries]
        for key, count in Counter(keys).items():
            if count > 1:
                reports.append(
                    DuplicateSettingsReport(
                        duplicate_group_id=f"exact:{key}",
                        canonical_key=key,
                        duplicate_keys=[key],
                        severity=DangerLevel.CRITICAL
                        if key in PHASE_LOCKED_TRUE_KEYS
                        else DangerLevel.HIGH,
                        recommended_action="Remove exact duplicate key from registry.",
                        auto_migration_available=False,
                    )
                )
        key_set = set(keys)
        for canonical, aliases in CANONICAL_DUPLICATE_GROUPS.items():
            present = sorted(key_set.intersection(aliases))
            dangerous = bool(set(present).intersection(PHASE_LOCKED_TRUE_KEYS))
            if len(present) > 1:
                reports.append(
                    DuplicateSettingsReport(
                        duplicate_group_id=f"semantic:{canonical}",
                        canonical_key=canonical,
                        duplicate_keys=present,
                        severity=DangerLevel.CRITICAL if dangerous else DangerLevel.MEDIUM,
                        recommended_action=f"Use canonical key `{canonical}` and migrate aliases.",
                        auto_migration_available=not dangerous,
                    )
                )
        return reports

    def assert_no_blocking_duplicates(self, entries: list[SettingsRegistryEntry]) -> None:
        blocking = [
            report
            for report in self.detect(entries)
            if report.severity in {DangerLevel.HIGH, DangerLevel.DANGEROUS, DangerLevel.CRITICAL}
        ]
        if blocking:
            keys = ", ".join(report.duplicate_group_id for report in blocking)
            raise ValueError(f"Blocking duplicate settings detected: {keys}")
