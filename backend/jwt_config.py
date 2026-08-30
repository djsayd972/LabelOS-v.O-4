"""Shared JWT secret configuration.

The application must not silently use a predictable signing secret in deployed
environments. Local/test runs may opt into a development fallback so legacy test
fixtures and ad-hoc development remain usable without weakening production.
"""

import os

from app_config import is_production_like

DEFAULT_DEVELOPMENT_JWT_SECRET = "labelos-development-secret-not-for-production"
_INSECURE_LEGACY_SECRETS = {
    "",
    "secret",
    "labelos-secret-key-change-in-production",
    DEFAULT_DEVELOPMENT_JWT_SECRET,
}
def get_jwt_secret() -> str:
    """Return a JWT signing secret, rejecting missing/weak secrets in production."""
    secret = os.environ.get("JWT_SECRET", "").strip()

    if secret and secret not in _INSECURE_LEGACY_SECRETS and (len(secret) >= 32 or not is_production_like()):
        return secret

    if is_production_like():
        raise RuntimeError(
            "JWT_SECRET must be set to a strong, non-default value when "
            "APP_ENV/ENV is production-like."
        )

    return DEFAULT_DEVELOPMENT_JWT_SECRET
