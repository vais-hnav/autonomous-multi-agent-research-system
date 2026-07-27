"""Tests for the model benchmark without a real model or network."""

import asyncio

from openscholar.config import Settings
from openscholar.llm import FakeLanguageModel
from openscholar.llm.benchmark import run_model_benchmark
from openscholar.llm.preflight import build_model_preflight_report

GIB = 1024**3


def test_benchmark_uses_language_model_boundary_offline() -> None:
    preflight = build_model_preflight_report(
        Settings(),
        total_memory_bytes=16 * GIB,
        system="Darwin",
        machine="arm64",
    )
    model = FakeLanguageModel(responses=['{"status":"ready"}'])

    report = asyncio.run(run_model_benchmark(model, preflight))

    assert report.preflight == preflight
    assert report.metadata.provider == "fake"
    assert report.wall_time_seconds >= 0
    assert report.completion_tokens_per_second is None
    assert len(model.requests) == 1
