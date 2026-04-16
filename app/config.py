"""Application configuration loaded from environment variables.

Single source of truth for runtime config. Imported once and reused via
`get_settings()` which is cached for the process lifetime.
"""

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Database
    database_url: str = Field(
        default="postgresql+asyncpg://postgres:postgres@localhost:5432/jobtracker",
        alias="DATABASE_URL",
    )

    # JWT
    jwt_secret: str = Field(default="dev-secret-change-me", alias="JWT_SECRET")
    jwt_refresh_secret: str = Field(
        default="dev-refresh-secret-change-me", alias="JWT_REFRESH_SECRET"
    )
    jwt_algorithm: str = Field(default="HS256", alias="JWT_ALGORITHM")
    access_token_ttl_minutes: int = Field(default=30, alias="ACCESS_TOKEN_TTL_MINUTES")
    refresh_token_ttl_days: int = Field(default=14, alias="REFRESH_TOKEN_TTL_DAYS")

    # CORS
    cors_origins: str = Field(default="*", alias="CORS_ORIGINS")

    # App
    app_env: str = Field(default="development", alias="APP_ENV")

    @property
    def cors_origins_list(self) -> list[str]:
        if self.cors_origins == "*":
            return ["*"]
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
