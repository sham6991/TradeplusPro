from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from backend.core.constants import CURRENT_PHASE, RELEASE_CANDIDATE_VERSION
from backend.main import app

client = TestClient(app)


def test_phase14_health_status_and_release_version() -> None:
    health = client.get("/health")
    assert health.status_code == 200
    payload = health.json()

    assert payload["status"] == "ok"
    assert payload["phase"] == CURRENT_PHASE == 14
    assert payload["version"] == RELEASE_CANDIDATE_VERSION == "0.14.0-rc1"
    assert payload["mode"] == "DRY_RUN"
    assert payload["real_trading_enabled"] is False


def test_release_candidate_markers_are_frozen() -> None:
    assert Path("VERSION").read_text(encoding="utf-8").strip() == RELEASE_CANDIDATE_VERSION

    release_notes = Path("RELEASE_CANDIDATE.md").read_text(encoding="utf-8")
    assert RELEASE_CANDIDATE_VERSION in release_notes
    assert "Phase 14" in release_notes
    assert "controlled 1-lot" in release_notes.lower()
    assert "No Phase 15" in release_notes


def test_single_backend_entrypoint_and_no_duplicate_servers() -> None:
    main_files = [
        path
        for path in Path("backend").rglob("*.py")
        if "FastAPI(" in path.read_text(encoding="utf-8")
    ]
    assert [path.as_posix() for path in main_files] == ["backend/main.py"]

    app_status = client.get("/api/status").json()["data"]
    assert app_status["phase"] == 14
    assert app_status["release_candidate_version"] == RELEASE_CANDIDATE_VERSION
    assert app_status["real_mode_limitation"] == "CONTROLLED_1_LOT_ONLY"
    assert app_status["max_real_lots"] == 1
    assert app_status["real_expansion_allowed"] is False


def test_final_documentation_freeze_files_exist() -> None:
    required_docs = (
        "docs/PHASE14_REPO_AUDIT.md",
        "docs/FINAL_SETTINGS_AUDIT.md",
        "docs/FINAL_REAL_MODE_SAFETY_AUDIT.md",
        "docs/PERFORMANCE_REVIEW.md",
        "docs/FINAL_SECURITY_REVIEW.md",
        "docs/FINAL_RELEASE_CANDIDATE.md",
        "docs/FINAL_OPERATOR_GUIDE.md",
        "docs/FINAL_TROUBLESHOOTING.md",
        "docs/FINAL_SAFETY_LIMITATIONS.md",
        "docs/FINAL_PHASE_MAP.md",
        "docs/zerodha_kite_contract_notes.md",
    )

    for doc in required_docs:
        text = Path(doc).read_text(encoding="utf-8")
        assert "Phase 14" in text or "phase 14" in text.lower(), doc

