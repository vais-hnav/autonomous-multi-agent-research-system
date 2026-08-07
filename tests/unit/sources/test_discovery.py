"""Tests for recoverable multi-source discovery."""

import asyncio
from datetime import UTC, datetime

from openscholar.sources import (
    FakeSourceConnector,
    SourceRecord,
    SourceSearchRequest,
    SourceUnavailableError,
    search_connectors,
)


def test_partial_connector_outage_preserves_records_and_warning() -> None:
    record = SourceRecord(
        connector="arxiv",
        native_id="2501.12345",
        title="Available Work",
        canonical_url="https://arxiv.org/abs/2501.12345",
        retrieved_at=datetime(2026, 8, 5, tzinfo=UTC),
    )
    available = FakeSourceConnector(name="arxiv", responses=[(record,)])
    unavailable = FakeSourceConnector(
        name="openalex",
        responses=[SourceUnavailableError("temporary outage")],
    )

    result = asyncio.run(
        search_connectors(
            (available, unavailable),
            SourceSearchRequest(query="research", limit=3),
        )
    )

    assert result.records == (record,)
    assert len(result.warnings) == 1
    assert result.warnings[0].connector == "openalex"
    assert result.warnings[0].error_type == "SourceUnavailableError"
