"""Tests for the offline language-model boundary."""

import asyncio
from typing import Literal

import pytest
from pydantic import BaseModel, ConfigDict, ValidationError

from openscholar.llm import (
    FakeLanguageModel,
    InvalidModelOutputError,
    LanguageModel,
    ModelRequest,
)


class AnswerSchema(BaseModel):
    """Small output schema used only by these contract tests."""

    model_config = ConfigDict(frozen=True)

    answer: str
    confidence: Literal["low", "high"]


def test_fake_model_returns_validated_structured_output() -> None:
    request = ModelRequest(
        system_prompt="Return a short answer.",
        user_prompt="What does an LLM boundary protect?",
    )
    model: LanguageModel = FakeLanguageModel(
        responses=[
            '{"answer":"Provider independence","confidence":"high"}',
        ]
    )

    response = asyncio.run(model.generate_structured(request, AnswerSchema))

    assert response.output == AnswerSchema(
        answer="Provider independence",
        confidence="high",
    )
    assert response.metadata.provider == "fake"
    assert response.metadata.model == "scripted-test-model"


def test_fake_model_records_requests_without_ollama() -> None:
    request = ModelRequest(
        system_prompt="Return a short answer.",
        user_prompt="Can this test run offline?",
    )
    model = FakeLanguageModel(
        responses=['{"answer":"Yes","confidence":"high"}'],
    )

    asyncio.run(model.generate_structured(request, AnswerSchema))

    assert model.requests == [request]
    assert model.responses == []


def test_fake_model_rejects_output_that_does_not_match_schema() -> None:
    request = ModelRequest(
        system_prompt="Return a short answer.",
        user_prompt="Return an allowed confidence value.",
    )
    model = FakeLanguageModel(
        responses=['{"answer":"Maybe","confidence":"medium"}'],
    )

    with pytest.raises(InvalidModelOutputError, match="schema"):
        asyncio.run(model.generate_structured(request, AnswerSchema))


def test_model_request_rejects_empty_prompts() -> None:
    with pytest.raises(ValidationError):
        ModelRequest(system_prompt="", user_prompt="")
