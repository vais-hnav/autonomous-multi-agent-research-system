"""Tests for bounded schema repair at the language-model boundary."""

import asyncio
from typing import Literal

import pytest
from pydantic import BaseModel, ConfigDict

from openscholar.llm import (
    FakeLanguageModel,
    InvalidModelOutputError,
    ModelRequest,
    ModelTimeoutError,
    ModelUnavailableError,
    generate_structured_with_repair,
)


class AnswerSchema(BaseModel):
    """Small output schema used only by these contract tests."""

    model_config = ConfigDict(frozen=True)

    answer: str
    confidence: Literal["low", "high"]


def test_generate_structured_with_repair_recovers_from_invalid_output() -> None:
    request = ModelRequest(
        system_prompt="Return a short answer.",
        user_prompt="What does a repair attempt do?",
    )
    model = FakeLanguageModel(
        responses=[
            '{"answer":"Maybe","confidence":"medium"}',
            '{"answer":"Provider independence","confidence":"high"}',
        ]
    )

    response = asyncio.run(
        generate_structured_with_repair(model, request, AnswerSchema)
    )

    assert response.output == AnswerSchema(
        answer="Provider independence",
        confidence="high",
    )
    assert len(model.requests) == 2
    assert model.requests[0] == request
    assert model.requests[1].user_prompt == request.user_prompt
    assert model.requests[1].system_prompt != request.system_prompt


def test_generate_structured_with_repair_stops_after_second_invalid_output() -> None:
    request = ModelRequest(
        system_prompt="Return a short answer.",
        user_prompt="What happens if the second attempt is also bad?",
    )
    model = FakeLanguageModel(
        responses=[
            '{"answer":"Maybe","confidence":"medium"}',
            '{"answer":"Still maybe","confidence":"medium"}',
        ]
    )

    with pytest.raises(InvalidModelOutputError, match="repair attempt"):
        asyncio.run(generate_structured_with_repair(model, request, AnswerSchema))

    assert len(model.requests) == 2


def test_generate_structured_with_repair_does_not_retry_unavailable_model() -> None:
    request = ModelRequest(
        system_prompt="Return a short answer.",
        user_prompt="What if the model is unavailable?",
    )
    model = FakeLanguageModel(
        responses=[ModelUnavailableError("Model is not available")]
    )

    with pytest.raises(ModelUnavailableError, match="not available"):
        asyncio.run(generate_structured_with_repair(model, request, AnswerSchema))


def test_generate_structured_with_repair_does_not_retry_timeout_model() -> None:
    request = ModelRequest(
        system_prompt="Return a short answer.",
        user_prompt="What if the model times out?",
    )
    model = FakeLanguageModel(responses=[ModelTimeoutError("Model timed out")])

    with pytest.raises(ModelTimeoutError, match="timed out"):
        asyncio.run(generate_structured_with_repair(model, request, AnswerSchema))

    assert model.requests == [request]
