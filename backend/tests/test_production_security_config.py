"""Launch-critical tests that do not require external services."""

import pytest

from app_config import configured_cors_origins, demo_mode_enabled
from jwt_config import DEFAULT_DEVELOPMENT_JWT_SECRET, get_jwt_secret


@pytest.mark.parametrize("environment", ["prod", "production", "staging"])
def test_production_rejects_missing_and_short_jwt_secret(monkeypatch, environment):
    monkeypatch.setenv("APP_ENV", environment)
    monkeypatch.delenv("JWT_SECRET", raising=False)
    with pytest.raises(RuntimeError):
        get_jwt_secret()
    monkeypatch.setenv("JWT_SECRET", "too-short")
    with pytest.raises(RuntimeError):
        get_jwt_secret()


def test_development_fallback_is_not_available_in_production(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("JWT_SECRET", DEFAULT_DEVELOPMENT_JWT_SECRET)
    with pytest.raises(RuntimeError):
        get_jwt_secret()


def test_production_cors_must_be_explicit(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("CORS_ORIGINS", "*")
    with pytest.raises(RuntimeError):
        configured_cors_origins()
    monkeypatch.setenv("CORS_ORIGINS", "https://label.example, https://admin.example")
    assert configured_cors_origins() == ["https://label.example", "https://admin.example"]


def test_demo_mode_defaults_off_in_production(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.delenv("ENABLE_DEMO_MODE", raising=False)
    assert demo_mode_enabled() is False
