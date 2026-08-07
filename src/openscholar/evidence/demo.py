"""Runnable Milestone 3 demo using live arXiv and local Ollama."""

import argparse
import asyncio
import sys

from openscholar.config import get_settings
from openscholar.evidence.pipeline import run_evidence_slice
from openscholar.evidence.types import EvidenceSliceRequest, EvidenceSliceStatus
from openscholar.llm.ollama import OllamaLanguageModel
from openscholar.llm.preflight import build_model_preflight_report
from openscholar.sources.arxiv import ArxivConnector

_DEFAULT_QUESTION = (
    "What benefits and limitations do selected arXiv abstracts report for "
    "retrieval-augmented generation?"
)
_DEFAULT_QUERY = "retrieval augmented generation benefits limitations"


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run the bounded Milestone 3 arXiv evidence demo.",
    )
    parser.add_argument("--question", default=_DEFAULT_QUESTION)
    parser.add_argument(
        "--query",
        action="append",
        dest="queries",
        help="arXiv query; repeat at most three times",
    )
    return parser.parse_args()


async def _run_configured_demo(
    question: str,
    queries: tuple[str, ...],
) -> int:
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
    result = await run_evidence_slice(
        EvidenceSliceRequest(question=question, queries=queries),
        ArxivConnector(),
        model,
    )

    if result.status == EvidenceSliceStatus.COMPLETED_VERIFIED:
        if result.report is None:
            raise AssertionError("verified result did not contain a report")
        print(result.report.markdown)
        if result.model_metadata is not None:
            digest = result.model_metadata.digest or "unresolved"
            print(
                "\n---\n"
                f"Model: {result.model_metadata.model} ({digest}) | "
                f"Report words: {result.report.word_count}"
            )
        return 0

    message = result.failure or "No additional failure detail was recorded."
    print(f"{result.status.value}: {message}", file=sys.stderr)
    if result.status == EvidenceSliceStatus.COMPLETED_INSUFFICIENT_EVIDENCE:
        return 2
    return 1


def main() -> int:
    """Run the live evidence demo without downloading models or paid resources."""

    args = _parse_args()
    queries = tuple(args.queries or [_DEFAULT_QUERY])
    try:
        request = EvidenceSliceRequest(question=args.question, queries=queries)
    except ValueError as exc:
        print(f"invalid_request: {exc}", file=sys.stderr)
        return 2
    return asyncio.run(_run_configured_demo(request.question, request.queries))
