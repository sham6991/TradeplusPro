from __future__ import annotations

from pathlib import Path

from tools.devils_audit import write_reports


def test_final_trust_reports_are_generated_and_truthful() -> None:
    result = write_reports()

    assert result["summary"]["CRITICAL"] == 0
    assert result["trust_level"] in {
        "DRY_RUN_READY",
        "PAPER_BACKTEST_ONLY",
        "CONTROLLED_1_LOT_READY_WITH_WARNINGS",
        "CONTROLLED_1_LOT_READY",
    }
    for report in result["reports"]:
        assert Path(report).exists(), report

    trust_report = Path("docs/FINAL_TRUST_REPORT.md").read_text(encoding="utf-8")
    assert "TRUST_LEVEL:" in trust_report
    assert "Do not operate controlled real mode" in trust_report

