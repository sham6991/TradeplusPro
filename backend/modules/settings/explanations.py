"""Tooltips and explanations registry."""

from __future__ import annotations


class SettingsExplanationsRegistry:
    def get(self, setting_key: str) -> str:
        return (
            f"`{setting_key}` is centrally governed by Module 9. "
            "Changes are validated, dependency-checked, safety-guarded, and audit logged."
        )
