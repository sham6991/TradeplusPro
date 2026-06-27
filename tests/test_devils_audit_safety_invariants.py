from __future__ import annotations

from tools.devils_audit import safety_invariants


def test_devils_audit_safety_invariants_all_pass() -> None:
    result = safety_invariants()

    assert result["summary"]["CRITICAL"] == 0
    failed = [item for item in result["results"] if not item["passed"]]
    assert failed == []

