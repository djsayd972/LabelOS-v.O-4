"""Production-sensitive application configuration helpers."""

import os

PRODUCTION_ENVIRONMENTS = {"prod", "production", "staging"}


def environment_name() -> str:
    return (os.getenv("APP_ENV") or os.getenv("ENV") or "development").strip().lower()


def is_production_like() -> bool:
    return environment_name() in PRODUCTION_ENVIRONMENTS


def configured_cors_origins() -> list[str]:
    raw = os.getenv("CORS_ORIGINS", "").strip()
    origins = [origin.strip() for origin in raw.split(",") if origin.strip()]
    if is_production_like() and (not origins or "*" in origins):
        raise RuntimeError("CORS_ORIGINS must list explicit origins in production-like environments")
    return origins or ["http://localhost:3000"]


def demo_mode_enabled() -> bool:
    configured = os.getenv("ENABLE_DEMO_MODE")
    if configured is None:
        return not is_production_like()
    return configured.strip().lower() in {"1", "true", "yes"}
