from pathlib import Path

from backend.core.masking import mask_api_key, mask_secret, redact_sensitive_dict
from backend.core.security import EncryptedJsonStore, WindowsDpapiProtector


def test_masking_and_recursive_redaction() -> None:
    assert mask_secret("abcdefghijkl") == "abcd********ijkl"
    assert mask_api_key("abcdefghij").startswith("abc")
    redacted = redact_sensitive_dict(
        {"api_secret": "secret", "nested": {"access_token": "token"}, "safe": 1}
    )
    assert redacted["api_secret"] == "[REDACTED]"
    assert redacted["nested"] == {"access_token": "[REDACTED]"}
    assert redacted["safe"] == 1


def test_windows_dpapi_store_does_not_write_plaintext(tmp_path: Path) -> None:
    path = tmp_path / "secret.bin"
    store = EncryptedJsonStore(path, WindowsDpapiProtector())
    store.save({"api_secret": "raw-secret-value"})
    assert b"raw-secret-value" not in path.read_bytes()
    assert store.load() == {"api_secret": "raw-secret-value"}
