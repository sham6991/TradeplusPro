from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from backend.main import app

client = TestClient(app)


def test_phase14_ui_and_status_surfaces_do_not_expose_secret_values() -> None:
    endpoints = (
        "/api/status",
        "/api/ui/app-shell",
        "/api/ui/dashboard",
        "/api/ui/alerts",
        "/api/ui/real-mode-readiness",
        "/api/connection/status",
        "/api/live-ops/status",
        "/api/live-ops/production-readiness",
    )
    serialized = "\n".join(str(client.get(endpoint).json()) for endpoint in endpoints).lower()
    serialized += Path("frontend/index.html").read_text(encoding="utf-8").lower()

    forbidden_values = (
        "sample-api-secret",
        "fake-access-token-never-expose",
        "fake-request-token",
        "sk-",
    )
    for secret in forbidden_values:
        assert secret not in serialized


def test_docs_and_release_notes_do_not_contain_plaintext_tokens() -> None:
    docs = [
        Path("README.md"),
        Path("RELEASE_CANDIDATE.md"),
        *Path("docs").glob("*.md"),
    ]
    combined = "\n".join(path.read_text(encoding="utf-8").lower() for path in docs)
    assert "fake-access-token-never-expose" not in combined
    assert "fake-request-token" not in combined
    assert "sample-api-secret" not in combined
    assert "sk-proj-" not in combined

