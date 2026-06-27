from __future__ import annotations

from pathlib import Path


def test_phase14_release_scripts_exist_and_chain_safe_checks() -> None:
    phase13_script = Path("scripts/check_phase13_live_ops.ps1")
    final_script = Path("scripts/final_release_check.ps1")

    assert phase13_script.exists()
    assert final_script.exists()

    final_text = final_script.read_text(encoding="utf-8")
    assert "doctor.ps1" in final_text
    assert "run_tests.ps1" in final_text
    assert "check_phase13_live_ops.ps1" in final_text
    assert "/api/status" in final_text
    assert "/api/ui/dashboard" in final_text
    assert "0.14.0-rc1" in final_text


def test_release_scripts_do_not_arm_or_place_real_orders() -> None:
    combined = "\n".join(
        [
            Path("scripts/check_phase13_live_ops.ps1").read_text(encoding="utf-8"),
            Path("scripts/final_release_check.ps1").read_text(encoding="utf-8"),
        ]
    ).lower()

    forbidden = (
        "/api/real-mode/arm",
        "/api/real-mode/entry",
        "/api/real-mode/protective-sl",
        "/api/real-mode/exit",
        "/api/broker-execution/real/entry",
        "place_order",
        "modify_order",
        "cancel_order",
    )
    for needle in forbidden:
        assert needle not in combined

