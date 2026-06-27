from pathlib import Path

from tests.phase3_helpers import connect_fake, fake_manager


def test_connection_status_and_audit_never_expose_secrets(tmp_path: Path) -> None:
    manager = fake_manager(tmp_path)
    manager.save_credentials("fake-api-key", "my-api-secret", save_credentials=False)
    connect_fake(manager)
    status_text = manager.get_connection_status().model_dump_json()
    audit_text = "\n".join(event.model_dump_json() for event in manager.audit.list_recent_events())
    for secret in (
        "my-api-secret",
        "fake-access-token-never-expose",
        "fake-request-token",
    ):
        assert secret not in status_text
        assert secret not in audit_text
