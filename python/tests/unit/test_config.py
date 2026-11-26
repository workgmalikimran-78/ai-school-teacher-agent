import os

from app.core.config import Settings, get_settings


def test_settings_default_values():
    settings = Settings(_env_file=None)

    assert settings.app_env == "development"
    assert settings.log_level == "INFO"
    assert settings.api_v1_prefix == "/api/v1"
    assert settings.service_name == "ai-school-teacher-ai-engine"


def test_settings_overridden_by_env(monkeypatch):
    monkeypatch.setenv("LOG_LEVEL", "DEBUG")
    get_settings.cache_clear()

    settings = get_settings()

    assert settings.log_level == "DEBUG"
    get_settings.cache_clear()
    os.environ.pop("LOG_LEVEL", None)
