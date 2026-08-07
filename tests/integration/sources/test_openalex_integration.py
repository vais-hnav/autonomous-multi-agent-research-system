"""Opt-in anonymous no-spend check for the public OpenAlex API."""

import asyncio
import os

import pytest

from openscholar.sources import OpenAlexConnector, SourceSearchRequest

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(
        os.getenv("OPENSCHOLAR_RUN_OPENALEX_INTEGRATION") != "1",
        reason="set OPENSCHOLAR_RUN_OPENALEX_INTEGRATION=1 to contact OpenAlex",
    ),
]


def test_openalex_returns_one_normalised_record_without_paid_access() -> None:
    records = asyncio.run(
        OpenAlexConnector(api_key=None).search(
            SourceSearchRequest(query="retrieval augmented generation", limit=1)
        )
    )

    assert len(records) == 1
    record = records[0]
    assert record.connector == "openalex"
    assert record.native_id.startswith("W")
    assert record.title
    assert record.canonical_url.startswith("https://openalex.org/works/")
    assert record.permitted_evidence_tiers == ()
