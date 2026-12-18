"""Environment-based application configuration."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings loaded from environment variables."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "TradeGuard"
    environment: str = "development"
    database_url: str = (
        "postgresql+psycopg://tradeguard_dev:local-only-change-me@localhost:5432/tradeguard_dev"
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

