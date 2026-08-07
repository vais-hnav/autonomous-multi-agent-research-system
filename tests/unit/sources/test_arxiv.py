"""Tests for the bounded arXiv Atom adapter."""

import asyncio
from dataclasses import dataclass, field
from urllib.parse import parse_qs, urlparse

import pytest

from openscholar.sources import (
    ArxivConnector,
    InvalidSourceResponseError,
    SourceSearchRequest,
    SourceTimeoutError,
)

_ATOM_FEED = b"""<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <entry>
    <id>http://arxiv.org/abs/2501.12345v2</id>
    <title>  A\n Bounded   Research Result </title>
    <summary>The authors report\n a bounded result.</summary>
    <published>2025-01-20T10:30:00Z</published>
    <author><name>Ada Researcher</name></author>
    <author><name>Lin Scientist</name></author>
  </entry>
</feed>
"""


@dataclass(slots=True)
class _FakeTransport:
    response: bytes | Exception
    urls: list[str] = field(default_factory=list)

    def request_bytes(self, url: str, timeout_seconds: float) -> bytes:
        self.urls.append(url)
        assert timeout_seconds == 3
        if isinstance(self.response, Exception):
            raise self.response
        return self.response


def test_arxiv_connector_normalises_atom_entries_and_bounds_query() -> None:
    transport = _FakeTransport(_ATOM_FEED)
    connector = ArxivConnector(
        timeout_seconds=3,
        max_retries=0,
        min_interval_seconds=0,
        transport=transport,
    )

    records = asyncio.run(
        connector.search(SourceSearchRequest(query="bounded research", limit=3))
    )
    cached_records = asyncio.run(
        connector.search(SourceSearchRequest(query="bounded research", limit=3))
    )

    assert len(records) == 1
    assert cached_records == records
    assert len(transport.urls) == 1
    record = records[0]
    assert record.connector == "arxiv"
    assert record.native_id == "2501.12345"
    assert record.title == "A Bounded Research Result"
    assert record.abstract == "The authors report a bounded result."
    assert record.authors == ("Ada Researcher", "Lin Scientist")
    assert record.published_date is not None
    assert record.canonical_url == "https://arxiv.org/abs/2501.12345"
    assert record.retrieved_at.utcoffset() is not None

    query = parse_qs(urlparse(transport.urls[0]).query)
    assert query["search_query"] == ["all:bounded research"]
    assert query["max_results"] == ["3"]
    assert query["sortBy"] == ["relevance"]


def test_arxiv_connector_maps_timeout_to_typed_failure() -> None:
    connector = ArxivConnector(
        timeout_seconds=3,
        max_retries=0,
        min_interval_seconds=0,
        transport=_FakeTransport(TimeoutError("slow")),
    )

    with pytest.raises(SourceTimeoutError, match="3-second"):
        asyncio.run(
            connector.search(SourceSearchRequest(query="bounded research", limit=3))
        )


def test_arxiv_connector_rejects_invalid_xml() -> None:
    connector = ArxivConnector(
        timeout_seconds=3,
        max_retries=0,
        min_interval_seconds=0,
        transport=_FakeTransport(b"not XML"),
    )

    with pytest.raises(InvalidSourceResponseError, match="Atom XML"):
        asyncio.run(
            connector.search(SourceSearchRequest(query="bounded research", limit=3))
        )
