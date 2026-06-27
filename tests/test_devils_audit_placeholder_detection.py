from __future__ import annotations

from pathlib import Path

from tools.devils_audit import placeholder_audit


def test_placeholder_audit_has_no_dangerous_true_defaults() -> None:
    result = placeholder_audit()

    assert result["summary"]["CRITICAL"] == 0


def test_stale_frontend_placeholder_wording_was_repaired() -> None:
    checked = [
        Path("scripts/doctor.ps1"),
        Path("docs/PROJECT_STRUCTURE.md"),
        Path("docs/REPOSITORY_AUDIT.md"),
    ]
    combined = "\n".join(path.read_text(encoding="utf-8").lower() for path in checked)
    assert "static placeholder" not in combined
    assert "placeholder frontend" not in combined

