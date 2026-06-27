from __future__ import annotations

from tools.devils_audit import secret_safety


def test_secret_safety_audit_has_no_actual_secret_leaks() -> None:
    result = secret_safety()

    assert result["summary"]["CRITICAL"] == 0
    for surface in result["checked"]:
        if str(surface["surface"]).startswith("/api") or str(surface["surface"]).startswith(
            "frontend"
        ):
            assert surface["secret_value_hits"] == []
