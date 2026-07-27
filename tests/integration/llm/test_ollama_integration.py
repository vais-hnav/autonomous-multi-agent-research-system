"""Opt-in checks against a real local Ollama service and installed model."""

import asyncio
import os
from typing import Literal, Self

import pytest
from pydantic import BaseModel, ConfigDict, model_validator

from openscholar.llm import (
    InvalidModelOutputError,
    ModelRequest,
    ModelTimeoutError,
    ModelUnavailableError,
    OllamaLanguageModel,
)

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(
        os.getenv("OPENSCHOLAR_RUN_OLLAMA_INTEGRATION") != "1",
        reason="set OPENSCHOLAR_RUN_OLLAMA_INTEGRATION=1 to use local Ollama",
    ),
]


class ReadySchema(BaseModel):
    model_config = ConfigDict(frozen=True)

    status: Literal["ready"]


class AlwaysInvalidSchema(BaseModel):
    model_config = ConfigDict(frozen=True)

    answer: str

    @model_validator(mode="after")
    def reject_every_answer(self) -> Self:
        """Make local validation fail after Ollama satisfies the JSON schema."""

        msg = "deliberate integration-test rejection"
        raise ValueError(msg)


def _configured_adapter(*, timeout_seconds: float = 180) -> OllamaLanguageModel:
    return OllamaLanguageModel(
        base_url=os.getenv(
            "OPENSCHOLAR_OLLAMA_BASE_URL",
            "http://127.0.0.1:11434",
        ),
        model=os.getenv(
            "OPENSCHOLAR_LLM_MODEL",
            "qwen3.5:9b-q4_K_M",
        ),
        context_window=int(os.getenv("OPENSCHOLAR_LLM_CONTEXT_WINDOW", "16384")),
        timeout_seconds=timeout_seconds,
    )


def test_real_ollama_success_path() -> None:
    request = ModelRequest(
        system_prompt='Return only JSON: {"status":"ready"}.',
        user_prompt="Confirm readiness.",
    )

    response = asyncio.run(
        _configured_adapter().generate_structured(request, ReadySchema)
    )

    assert response.output.status == "ready"
    assert response.metadata.provider == "ollama"
    assert response.metadata.digest


def test_ollama_unavailable_path() -> None:
    adapter = OllamaLanguageModel(
        base_url="http://127.0.0.1:1",
        model="integration-test-model",
        context_window=2_048,
        timeout_seconds=0.1,
    )
    request = ModelRequest(system_prompt="Return JSON.", user_prompt="Hello.")

    with pytest.raises(ModelUnavailableError):
        asyncio.run(adapter.generate_structured(request, ReadySchema))


def test_real_ollama_timeout_path() -> None:
    request = ModelRequest(system_prompt="Return JSON.", user_prompt="Hello.")

    with pytest.raises(ModelTimeoutError):
        asyncio.run(
            _configured_adapter(timeout_seconds=0.000_001).generate_structured(
                request,
                ReadySchema,
            )
        )


def test_real_ollama_invalid_output_path() -> None:
    request = ModelRequest(
        system_prompt="Return JSON with one answer string.",
        user_prompt="Say ready.",
    )

    with pytest.raises(InvalidModelOutputError):
        asyncio.run(
            _configured_adapter().generate_structured(
                request,
                AlwaysInvalidSchema,
            )
        )
