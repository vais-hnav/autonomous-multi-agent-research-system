"""Tests for validated application settings."""

import pytest
from pydantic import ValidationError

from openscholar.config import Environment, Settings
from openscholar.llm import ModelProfileName


def test_settings_have_safe_local_defaults() -> None:
    settings = Settings()

    assert settings.app_name == "OpenScholar"
    assert settings.environment is Environment.DEVELOPMENT
    assert settings.log_level == "INFO"
    assert settings.json_logs is True
    assert settings.llm_provider == "ollama"
    assert settings.llm_profile is None
    assert settings.llm_model is None
    assert settings.llm_context_window is None
    assert settings.llm_max_output_tokens == 2_048
    assert settings.llm_thinking is False
    assert settings.llm_timeout_seconds == 180
    assert settings.openalex_api_key is None


def test_settings_read_prefixed_environment_variables(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("OPENSCHOLAR_ENVIRONMENT", "test")
    monkeypatch.setenv("OPENSCHOLAR_LOG_LEVEL", "DEBUG")
    monkeypatch.setenv("OPENSCHOLAR_JSON_LOGS", "false")
    monkeypatch.setenv("OPENSCHOLAR_LLM_PROFILE", "lightweight")
    monkeypatch.setenv("OPENSCHOLAR_LLM_MODEL", "local-test-model")
    monkeypatch.setenv("OPENSCHOLAR_LLM_CONTEXT_WINDOW", "4096")
    monkeypatch.setenv("OPENSCHOLAR_LLM_MAX_OUTPUT_TOKENS", "512")
    monkeypatch.setenv("OPENSCHOLAR_LLM_THINKING", "true")
    monkeypatch.setenv("OPENSCHOLAR_LLM_TIMEOUT_SECONDS", "30")
    monkeypatch.setenv("OPENSCHOLAR_OLLAMA_BASE_URL", "http://localhost:9999")
    monkeypatch.setenv("OPENSCHOLAR_OPENALEX_API_KEY", "test-openalex-key")

    settings = Settings()

    assert settings.environment is Environment.TEST
    assert settings.log_level == "DEBUG"
    assert settings.json_logs is False
    assert settings.llm_profile is ModelProfileName.LIGHTWEIGHT
    assert settings.llm_model == "local-test-model"
    assert settings.llm_context_window == 4096
    assert settings.llm_max_output_tokens == 512
    assert settings.llm_thinking is True
    assert settings.llm_timeout_seconds == 30
    assert str(settings.ollama_base_url) == "http://localhost:9999/"
    assert settings.openalex_api_key is not None
    assert settings.openalex_api_key.get_secret_value() == "test-openalex-key"


def test_settings_reject_unknown_log_level(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("OPENSCHOLAR_LOG_LEVEL", "VERBOSE")

    with pytest.raises(ValidationError):
        Settings()


def test_settings_reject_unsafe_llm_limits(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("OPENSCHOLAR_LLM_CONTEXT_WINDOW", "1000000")
    monkeypatch.setenv("OPENSCHOLAR_LLM_MAX_OUTPUT_TOKENS", "1000000")
    monkeypatch.setenv("OPENSCHOLAR_LLM_TIMEOUT_SECONDS", "0")

    with pytest.raises(ValidationError):
        Settings()
