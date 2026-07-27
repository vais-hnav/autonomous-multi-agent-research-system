"""Tests for deterministic hardware profile selection and preflight."""

from openscholar.config import Settings
from openscholar.llm import ModelProfileName
from openscholar.llm.preflight import build_model_preflight_report
from openscholar.llm.profiles import select_model_profile

GIB = 1024**3


def test_memory_selects_each_supported_profile() -> None:
    assert select_model_profile(8 * GIB).name is ModelProfileName.LIGHTWEIGHT
    assert select_model_profile(16 * GIB).name is ModelProfileName.DEFAULT
    assert select_model_profile(32 * GIB).name is ModelProfileName.STRONG


def test_preflight_resolves_default_profile_for_16_gib_machine() -> None:
    report = build_model_preflight_report(
        Settings(),
        total_memory_bytes=16 * GIB,
        system="Darwin",
        machine="arm64",
    )

    assert report.profile is ModelProfileName.DEFAULT
    assert report.profile_source == "memory"
    assert report.model == "qwen3.5:9b-q4_K_M"
    assert report.context_window == 16_384
    assert report.timeout_seconds == 180
    assert report.supported is True
    assert report.warnings == ()


def test_preflight_honours_environment_overrides_and_warns() -> None:
    settings = Settings(
        llm_profile=ModelProfileName.STRONG,
        llm_model="custom-local-model",
        llm_context_window=32_768,
    )

    report = build_model_preflight_report(
        settings,
        total_memory_bytes=16 * GIB,
        system="Darwin",
        machine="arm64",
    )

    assert report.profile is ModelProfileName.STRONG
    assert report.profile_source == "environment"
    assert report.model == "custom-local-model"
    assert report.context_window == 32_768
    assert report.supported is False
    assert len(report.warnings) == 3
