"""Opt-in live check for the public arXiv Atom API."""

import asyncio
import os

import pytest

from openscholar.sources import ArxivConnector, SourceSearchRequest

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(
        os.getenv("OPENSCHOLAR_RUN_ARXIV_INTEGRATION") != "1",
        reason="set OPENSCHOLAR_RUN_ARXIV_INTEGRATION=1 to contact arXiv",
    ),
]


def test_arxiv_returns_one_normalised_record() -> None:
    records = asyncio.run(
        ArxivConnector().search(
            SourceSearchRequest(
                query="retrieval augmented generation",
                limit=1,
            )
        )
    )

    assert len(records) == 1
    record = records[0]
    assert record.connector == "arxiv"
    assert record.native_id
    assert record.title
    assert record.canonical_url.startswith("https://arxiv.org/abs/")
    assert record.abstract
    assert record.retrieved_at.utcoffset() is not None
