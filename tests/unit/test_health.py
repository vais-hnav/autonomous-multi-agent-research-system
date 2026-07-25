"""Tests for the local health report."""

import platform

from openscholar.config import Environment, Settings
from openscholar.health import HealthStatus, build_health_report


def test_health_report_uses_validated_settings() -> None:
    settings = Settings()

    report = build_health_report(settings)

    assert report.status is HealthStatus.OK
    assert report.service == "OpenScholar"
    assert report.environment == settings.environment
    assert report.python_version == platform.python_version()


def test_health_report_preserves_test_environment() -> None:
    settings = Settings(environment=Environment.TEST)

    report = build_health_report(settings)

    assert report.environment is Environment.TEST
