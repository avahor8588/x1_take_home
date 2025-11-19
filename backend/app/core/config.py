from functools import lru_cache
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Sandboxes"
    secret_key: str = Field(..., description="Encryption secret for Fernet")
    api_key_prefix: str = "sbx"
    database_url: str = "sqlite+aiosqlite:///./sandbox.db"
    max_sandboxes_per_user: int = 5
    request_rate_limit_per_minute: int = 120
    log_retention_days: int = 7
    default_ttl_minutes: int = 60

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


@lru_cache
def get_settings() -> Settings:
    return Settings()

