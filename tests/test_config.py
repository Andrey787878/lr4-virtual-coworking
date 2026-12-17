import pytest

from lr4_foundation.config import Settings


def test_settings_read_process_configuration_from_environment(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://localhost/app")
    monkeypatch.setenv("APP_HOST", "127.0.0.2")
    monkeypatch.setenv("APP_PORT", "8123")
    monkeypatch.setenv("WORKER_POLL_SECONDS", "1.5")

    settings = Settings.from_environment()

    assert settings.database_url == "postgresql://localhost/app"
    assert settings.app_host == "127.0.0.2"
    assert settings.app_port == 8123
    assert settings.worker_poll_seconds == 1.5


def test_settings_require_postgresql_url(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "sqlite:///local.db")
    with pytest.raises(RuntimeError, match="must use PostgreSQL"):
        Settings.from_environment()


def test_settings_require_database_url(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with pytest.raises(RuntimeError, match="DATABASE_URL must be set"):
        Settings.from_environment()
