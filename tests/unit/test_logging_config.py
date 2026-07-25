"""Tests for structured logging."""

import json
import logging
from typing import cast

import pytest

from openscholar.logging_config import configure_logging


def test_json_logging_emits_expected_fields(
    capsys: pytest.CaptureFixture[str],
) -> None:
    configure_logging("INFO", json_output=True)

    logging.getLogger("openscholar.test").info(
        "Foundation ready",
        extra={"event": "foundation.ready", "component": "test"},
    )

    output = capsys.readouterr().err.strip()
    payload = cast("dict[str, object]", json.loads(output))

    assert payload["level"] == "INFO"
    assert payload["logger"] == "openscholar.test"
    assert payload["message"] == "Foundation ready"
    assert payload["event"] == "foundation.ready"
    assert payload["component"] == "test"
    assert isinstance(payload["timestamp"], str)
