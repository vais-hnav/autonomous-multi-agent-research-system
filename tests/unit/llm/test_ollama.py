"""Offline contract tests for the Ollama HTTP adapter."""

import asyncio
from dataclasses import dataclass, field
from typing import Literal

import pytest
from pydantic import BaseModel, ConfigDict

from openscholar.llm import (
    InvalidModelOutputError,
    ModelRequest,
    ModelTimeoutError,
    ModelUnavailableError,
    OllamaLanguageModel,
)

type ScriptedTransportResponse = dict[str, object] | Exception


class AnswerSchema(BaseModel):
    model_config = ConfigDict(frozen=True)

    answer: str
    confidence: Literal["low", "high"]


@dataclass
class ScriptedTransport:
    responses: list[ScriptedTransportResponse]
    calls: list[tuple[str, str, dict[str, object] | None, float]] = field(
        default_factory=list
    )

    def request_json(
        self,
        method: str,
        url: str,
        payload: dict[str, object] | None,
        timeout_seconds: float,
    ) -> dict[str, object]:
        self.calls.append((method, url, payload, timeout_seconds))
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response


def _request() -> ModelRequest:
    return ModelRequest(
        system_prompt="Return a short structured answer.",
        user_prompt="Why validate model output?",
    )


def _tags_response(model: str = "qwen3.5:9b-q4_K_M") -> dict[str, object]:
    return {
        "models": [
            {
                "name": model,
                "digest": "sha256:abc123",
            }
        ]
    }


def _adapter(transport: ScriptedTransport) -> OllamaLanguageModel:
    return OllamaLanguageModel(
        base_url="http://127.0.0.1:11434/",
        model="qwen3.5:9b-q4_K_M",
        context_window=16_384,
        timeout_seconds=5,
        transport=transport,
    )


def test_ollama_adapter_returns_validated_output_and_metadata() -> None:
    transport = ScriptedTransport(
        responses=[
            _tags_response(),
            {
                "model": "qwen3.5:9b-q4_K_M",
                "message": {
                    "role": "assistant",
                    "content": '{"answer":"Safety","confidence":"high"}',
                },
                "total_duration": 2_000_000_000,
                "load_duration": 100_000_000,
                "prompt_eval_count": 20,
                "eval_count": 5,
                "eval_duration": 1_000_000_000,
            },
        ]
    )

    response = asyncio.run(
        _adapter(transport).generate_structured(_request(), AnswerSchema)
    )

    assert response.output == AnswerSchema(answer="Safety", confidence="high")
    assert response.metadata.provider == "ollama"
    assert response.metadata.digest == "sha256:abc123"
    assert response.metadata.context_window == 16_384
    assert response.metadata.max_output_tokens == 2_048
    assert response.metadata.thinking_enabled is False
    assert response.metadata.temperature == 0
    assert response.metadata.timeout_seconds == 5
    assert response.metadata.completion_tokens == 5
    assert response.metadata.completion_duration_ns == 1_000_000_000
    assert [call[0] for call in transport.calls] == ["GET", "POST"]
    chat_payload = transport.calls[1][2]
    assert chat_payload is not None
    assert chat_payload["stream"] is False
    assert chat_payload["think"] is False
    assert chat_payload["format"] == AnswerSchema.model_json_schema()
    options = chat_payload["options"]
    assert isinstance(options, dict)
    assert options["num_predict"] == 2_048


def test_ollama_adapter_reports_unavailable_service() -> None:
    transport = ScriptedTransport(responses=[ConnectionError("connection refused")])

    with pytest.raises(ModelUnavailableError, match="unavailable"):
        asyncio.run(_adapter(transport).generate_structured(_request(), AnswerSchema))


def test_ollama_adapter_reports_timeout() -> None:
    transport = ScriptedTransport(responses=[TimeoutError("too slow")])

    with pytest.raises(ModelTimeoutError, match="timeout"):
        asyncio.run(_adapter(transport).generate_structured(_request(), AnswerSchema))


def test_ollama_adapter_reports_missing_model() -> None:
    transport = ScriptedTransport(responses=[_tags_response("another-model")])

    with pytest.raises(ModelUnavailableError, match="not installed"):
        asyncio.run(_adapter(transport).generate_structured(_request(), AnswerSchema))


def test_ollama_adapter_rejects_schema_invalid_output() -> None:
    transport = ScriptedTransport(
        responses=[
            _tags_response(),
            {
                "model": "qwen3.5:9b-q4_K_M",
                "message": {
                    "content": '{"answer":"Maybe","confidence":"medium"}',
                },
            },
        ]
    )

    with pytest.raises(InvalidModelOutputError, match="schema"):
        asyncio.run(_adapter(transport).generate_structured(_request(), AnswerSchema))
