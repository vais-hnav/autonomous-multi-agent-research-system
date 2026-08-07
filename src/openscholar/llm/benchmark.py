"""Small opt-in benchmark for the configured local Ollama model."""

import asyncio
import sys
from time import perf_counter
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from openscholar.config import get_settings
from openscholar.llm.errors import LanguageModelError
from openscholar.llm.ollama import OllamaLanguageModel
from openscholar.llm.preflight import (
    ModelPreflightReport,
    build_model_preflight_report,
)
from openscholar.llm.protocol import LanguageModel
from openscholar.llm.repair import generate_structured_with_repair
from openscholar.llm.types import ModelMetadata, ModelRequest


class _BenchmarkOutput(BaseModel):
    model_config = ConfigDict(frozen=True)

    status: Literal["ready"]


class ModelBenchmarkReport(BaseModel):
    """Reproducible result from one tiny schema-constrained generation."""

    model_config = ConfigDict(frozen=True)

    preflight: ModelPreflightReport
    metadata: ModelMetadata
    wall_time_seconds: float = Field(ge=0)
    completion_tokens_per_second: float | None = Field(default=None, ge=0)


class ModelBenchmarkFailure(BaseModel):
    """Machine-readable failure printed by the benchmark command."""

    model_config = ConfigDict(frozen=True)

    status: Literal["failed"] = "failed"
    error_type: str
    message: str


async def run_model_benchmark(
    model: LanguageModel,
    preflight: ModelPreflightReport,
) -> ModelBenchmarkReport:
    """Run one deterministic, low-cost local structured-output request."""

    request = ModelRequest(
        system_prompt=(
            'Return JSON with exactly one field: "status". '
            'The field value must be "ready".'
        ),
        user_prompt="Confirm that structured local generation is ready.",
    )
    started_at = perf_counter()
    response = await generate_structured_with_repair(
        model,
        request,
        _BenchmarkOutput,
    )
    wall_time_seconds = perf_counter() - started_at

    tokens_per_second: float | None = None
    if (
        response.metadata.completion_tokens is not None
        and response.metadata.completion_duration_ns
    ):
        tokens_per_second = round(
            response.metadata.completion_tokens
            / (response.metadata.completion_duration_ns / 1_000_000_000),
            2,
        )

    return ModelBenchmarkReport(
        preflight=preflight,
        metadata=response.metadata,
        wall_time_seconds=round(wall_time_seconds, 3),
        completion_tokens_per_second=tokens_per_second,
    )


async def _run_configured_benchmark() -> ModelBenchmarkReport:
    settings = get_settings()
    preflight = build_model_preflight_report(settings)
    model = OllamaLanguageModel(
        base_url=preflight.base_url,
        model=preflight.model,
        context_window=preflight.context_window,
        max_output_tokens=preflight.max_output_tokens,
        thinking=preflight.thinking_enabled,
        timeout_seconds=preflight.timeout_seconds,
    )
    return await run_model_benchmark(model, preflight)


def main() -> int:
    """Benchmark the configured Ollama model; never downloads a model."""

    try:
        report = asyncio.run(_run_configured_benchmark())
    except LanguageModelError as exc:
        failure = ModelBenchmarkFailure(
            error_type=type(exc).__name__,
            message=str(exc),
        )
        print(failure.model_dump_json(), file=sys.stderr)
        return 1

    print(report.model_dump_json())
    return 0
