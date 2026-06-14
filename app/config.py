from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    app_name: str = "Data Processing & ETL Backend System"
    app_env: str = "development"
    log_level: str = "INFO"

    database_url: str = "postgresql://etl_user:etl_password@localhost:5432/etl_db"

    etl_max_retries: int = 3
    etl_retry_delay_seconds: int = 2

    api_prefix: str = "/api/v1"


@lru_cache
def get_settings() -> Settings:
    return Settings()
