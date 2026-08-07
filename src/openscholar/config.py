"""Validated application configuration."""

from enum import StrEnum
from functools import lru_cache
from typing import Literal

from pydantic import Field, HttpUrl, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

from openscholar.llm.profiles import ModelProfileName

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
    llm_provider: Literal["ollama"] = "ollama"
    llm_profile: ModelProfileName | None = None
    llm_model: str | None = None
    llm_context_window: int | None = Field(default=None, ge=2_048, le=32_768)
    llm_max_output_tokens: int = Field(default=2_048, ge=64, le=8_192)
    llm_thinking: bool = False
    llm_timeout_seconds: float = Field(default=180.0, gt=0, le=600)
    ollama_base_url: HttpUrl = HttpUrl("http://127.0.0.1:11434")
    openalex_api_key: SecretStr | None = None


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return one validated settings object for the current process."""

    return Settings()
