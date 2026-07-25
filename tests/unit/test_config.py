"""Tests for validated application settings."""

import pytest
from pydantic import ValidationError

from openscholar.config import Environment, Settings


def test_settings_have_safe_local_defaults() -> None:
    settings = Settings()

    assert settings.app_name == "OpenScholar"
    assert settings.environment is Environment.DEVELOPMENT
    assert settings.log_level == "INFO"
    assert settings.json_logs is True


def test_settings_read_prefixed_environment_variables(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("OPENSCHOLAR_ENVIRONMENT", "test")
    monkeypatch.setenv("OPENSCHOLAR_LOG_LEVEL", "DEBUG")
    monkeypatch.setenv("OPENSCHOLAR_JSON_LOGS", "false")

    settings = Settings()

    assert settings.environment is Environment.TEST
    assert settings.log_level == "DEBUG"
    assert settings.json_logs is False


def test_settings_reject_unknown_log_level(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("OPENSCHOLAR_LOG_LEVEL", "VERBOSE")

    with pytest.raises(ValidationError):
        Settings()
