from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore"
    )

    # Database
    DATABASE_URL: str = Field(
        ...,
        description="PostgreSQL connection string"
    )

    # Redis
    REDIS_URL: str = Field(
        ...,
        description="Redis connection string"
    )

    # External APIs
    DOGRAH_API_URL: str = Field(
        ...,
        description="Dograh API endpoint"
    )

    BRASSRING_API_URL: str = Field(
        ...,
        description="BrassRing API endpoint"
    )

    # Application
    APP_NAME: str = Field(
        default="Distributed Async Interview Scheduler Engine"
    )

    APP_ENV: str = Field(
        default="development"
    )

    LOG_LEVEL: str = Field(
        default="INFO"
    )

    # Celery Settings
    CELERY_TIMEZONE: str = Field(
        default="UTC"
    )

    FETCH_BRASSRING_INTERVAL: int = Field(
        default=30,
        description="Seconds between BrassRing polling"
    )

    SCAN_PENDING_INTERVAL: int = Field(
        default=5,
        description="Seconds between pending interview scans"
    )

    # HTTP Settings
    HTTP_CONNECT_TIMEOUT: int = Field(
        default=5
    )

    HTTP_READ_TIMEOUT: int = Field(
        default=20
    )

    HTTP_WRITE_TIMEOUT: int = Field(
        default=20
    )

    # Retry Settings
    MAX_RETRY_COUNT: int = Field(
        default=3
    )

    RETRY_BACKOFF: bool = Field(
        default=True
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()