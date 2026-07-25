"""Validated application configuration."""

from enum import StrEnum
from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

type LogLevel = Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]


class Environment(StrEnum):
    """Runtime environment names supported by the local application."""

    DEVELOPMENT = "development"
    TEST = "test"


class Settings(BaseSettings):
    """Configuration loaded from environment variables and an optional .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="OPENSCHOLAR_",
        extra="ignore",
        frozen=True,
    )

    app_name: str = "OpenScholar"
    environment: Environment = Environment.DEVELOPMENT
    log_level: LogLevel = "INFO"
    json_logs: bool = True


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return one validated settings object for the current process."""

    return Settings()
