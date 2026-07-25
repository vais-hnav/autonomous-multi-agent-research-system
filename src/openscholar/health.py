"""Local application health check."""

import logging
import platform
from enum import StrEnum

from pydantic import BaseModel, ConfigDict

from openscholar.config import Environment, Settings, get_settings
from openscholar.logging_config import configure_logging


class HealthStatus(StrEnum):
    """Possible health states for the foundation milestone."""

    OK = "ok"


class HealthReport(BaseModel):
    """Machine-readable result of the local health check."""

    model_config = ConfigDict(frozen=True)

    status: HealthStatus
    service: str
    environment: Environment
    python_version: str


def build_health_report(settings: Settings) -> HealthReport:
    """Build a health report from already validated settings."""

    return HealthReport(
        status=HealthStatus.OK,
        service=settings.app_name,
        environment=settings.environment,
        python_version=platform.python_version(),
    )


def main() -> int:
    """Print the health report and return a process exit code."""

    settings = get_settings()
    configure_logging(settings.log_level, json_output=settings.json_logs)
    report = build_health_report(settings)

    logging.getLogger(__name__).info(
        "Health check completed",
        extra={"event": "health_check.completed", "component": "health"},
    )
    print(report.model_dump_json())
    return 0
