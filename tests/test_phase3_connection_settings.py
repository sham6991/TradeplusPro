from app.settings import Settings


def test_phase3_connection_settings_are_safe() -> None:
    settings = Settings()
    assert settings.local_server_host == "127.0.0.1"
    assert settings.local_server_port == 8000
    assert settings.kite_callback_path == "/kite/callback"
    assert settings.save_api_credentials is False
    assert settings.validate_session_on_startup is True
    assert settings.validate_session_before_real_order is True
    assert settings.require_static_ip_for_real_orders is True
    assert settings.allow_user_override_static_ip_warning is False
    assert settings.websocket_auto_connect_after_login is False
    assert settings.websocket_auto_reconnect_enabled is False
    assert settings.mask_secrets_in_ui is True
    assert settings.mask_secrets_in_logs is True
    assert settings.encrypt_api_credentials is True
    assert settings.store_secrets_unencrypted is False
    assert settings.expose_access_token_to_frontend is False
    assert settings.expose_api_secret_to_frontend is False
