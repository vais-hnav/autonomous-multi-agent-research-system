"""Tests for the offline scholarly source connector."""

import asyncio
from datetime import UTC, datetime

import pytest

from openscholar.sources import (
    FakeSourceConnector,
    SourceConnector,
    SourceRecord,
    SourceSearchRequest,
)


def _record() -> SourceRecord:
    return SourceRecord(
        connector="arxiv",
        native_id="2501.12345",
        title="A Small Research Result",
        canonical_url="https://arxiv.org/abs/2501.12345",
        retrieved_at=datetime(2026, 7, 27, tzinfo=UTC),
        abstract="The authors report a bounded result.",
    )


def test_fake_connector_returns_records_and_tracks_request() -> None:
    request = SourceSearchRequest(query="bounded research", limit=3)
    connector = FakeSourceConnector(name="arxiv", responses=[(_record(),)])
    source_connector: SourceConnector = connector

    records = asyncio.run(source_connector.search(request))

    assert records == (_record(),)
    assert connector.requests == [request]
    assert connector.responses == []


def test_fake_connector_rejects_response_above_request_limit() -> None:
    connector = FakeSourceConnector(
        name="arxiv",
        responses=[(_record(), _record())],
    )

    with pytest.raises(AssertionError, match="limit"):
        asyncio.run(
            connector.search(
                SourceSearchRequest(query="bounded research", limit=1),
            )
        )


def test_fake_connector_can_script_a_failure() -> None:
    connector = FakeSourceConnector(
        name="arxiv",
        responses=[TimeoutError("source timed out")],
    )

    with pytest.raises(TimeoutError, match="timed out"):
        asyncio.run(
            connector.search(
                SourceSearchRequest(query="bounded research", limit=3),
            )
        )
