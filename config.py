"""Application configuration with environment-based settings."""
import os
import secrets
from pydantic_settings import BaseSettings
from pydantic import field_validator
from functools import lru_cache

# Sentinel used to detect when SECRET_KEY was not explicitly set
_INSECURE_DEFAULT_KEY = "__KAIROS_INSECURE_DEFAULT__"


class Settings(BaseSettings):
    """Production-ready configuration."""

    # App
    APP_NAME: str = "KAIROS"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    ENV: str = "production"

    # Security — must be overridden in production via .env
    SECRET_KEY: str = _INSECURE_DEFAULT_KEY
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days

    # Database
    DATABASE_URL: str = "sqlite+aiosqlite:///./kairos.db"

    # AI — Gemini (primary). Up to 3 keys supported for automatic rotation on 429.
    # Add GEMINI_API_KEY_2 and GEMINI_API_KEY_3 in .env to enable rotation.
    GEMINI_API_KEY: str | None = None
    GEMINI_API_KEY_2: str | None = None
    GEMINI_API_KEY_3: str | None = None
    GEMINI_MODEL: str = "gemini-2.0-flash"
    ANTHROPIC_API_KEY: str | None = None
    AI_MODEL: str = "claude-sonnet-4-20250514"
    AI_MAX_TOKENS: int = 2000
    AI_TIMEOUT: int = 45

    # CORS — comma-separated list of allowed origins, or "*" for development only
    ALLOWED_ORIGINS: str = "*"

    # Rate Limiting (reserved for future middleware)
    RATE_LIMIT_PER_MINUTE: int = 60

    @field_validator("SECRET_KEY", mode="before")
    @classmethod
    def validate_secret_key(cls, v: str, info) -> str:
        if v != _INSECURE_DEFAULT_KEY:
            if len(v) < 32:
                raise ValueError("SECRET_KEY must be at least 32 characters long.")
            return v
        import os
        env = (info.data or {}).get("ENV") or os.getenv("ENV", "production")
        if env == "production":
            raise ValueError(
                "SECRET_KEY must be set in production. "
                "Generate one with: python -c \"import secrets; print(secrets.token_hex(32))\""
            )
        import warnings
        warnings.warn(
            "SECRET_KEY not set — using an ephemeral key. "
            "All sessions will be invalidated on restart.",
            stacklevel=2,
        )
        return secrets.token_hex(32)

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    return Settings()
