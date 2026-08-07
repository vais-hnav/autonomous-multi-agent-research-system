"""Tests for the no-spend OpenAlex adapter."""

import asyncio
import json
from dataclasses import dataclass, field

import pytest

from openscholar.sources import (
    OpenAlexConnector,
    SourceQuotaExhaustedError,
    SourceSearchRequest,
)
from openscholar.sources.openalex import _HttpResponse


def _work_response() -> _HttpResponse:
    payload = {
        "meta": {"cost_usd": 0.001},
        "results": [
            {
                "id": "https://openalex.org/W1234567890",
                "doi": "https://doi.org/10.1234/example",
                "ids": {
                    "openalex": "https://openalex.org/W1234567890",
                    "arxiv": "https://arxiv.org/abs/2501.12345",
                },
                "display_name": "A Shared Scholarly Work",
                "publication_date": "2025-01-20",
                "authorships": [
                    {"author": {"display_name": "Ada Researcher"}},
                    {"author": {"display_name": "Lin Scientist"}},
                ],
                "abstract_inverted_index": {
                    "The": [0],
                    "authors": [1],
                    "report": [2],
                    "a": [3],
                    "result.": [4],
                },
            }
        ],
    }
    return _HttpResponse(200, json.dumps(payload).encode(), {})


def _preflight_response(
    *, remaining: float = 1.0, prepaid: float = 0.0
) -> _HttpResponse:
    payload = {
        "rate_limit": {
            "daily_remaining_usd": remaining,
            "prepaid_balance_usd": prepaid,
            "endpoint_costs_usd": {"search": 0.001},
        }
    }
    return _HttpResponse(200, json.dumps(payload).encode(), {})


@dataclass(slots=True)
class _FakeTransport:
    responses: list[_HttpResponse | Exception]
    urls: list[str] = field(default_factory=list)

    def get(self, url: str, timeout_seconds: float) -> _HttpResponse:
        self.urls.append(url)
        assert timeout_seconds == 3
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response


def test_anonymous_search_normalises_and_caches_work() -> None:
    transport = _FakeTransport([_work_response()])
    connector = OpenAlexConnector(
        timeout_seconds=3,
        max_retries=0,
        min_interval_seconds=0,
        transport=transport,
    )
    request = SourceSearchRequest(query="shared work", limit=3)

    first = asyncio.run(connector.search(request))
    second = asyncio.run(connector.search(request))

    assert first == second
    assert len(transport.urls) == 1
    record = first[0]
    assert record.connector == "openalex"
    assert record.native_id == "W1234567890"
    assert record.abstract == "The authors report a result."
    assert record.authors == ("Ada Researcher", "Lin Scientist")
    assert "doi:10.1234/example" in record.identifiers
    assert "arxiv:2501.12345" in record.identifiers
    assert record.permitted_evidence_tiers == ()


def test_keyed_search_preflights_free_allowance() -> None:
    transport = _FakeTransport([_preflight_response(), _work_response()])
    connector = OpenAlexConnector(
        api_key="free-key",
        timeout_seconds=3,
        max_retries=0,
        min_interval_seconds=0,
        transport=transport,
    )

    records = asyncio.run(
        connector.search(SourceSearchRequest(query="shared work", limit=1))
    )

    assert len(records) == 1
    assert "/rate-limit?" in transport.urls[0]
    assert "/works?" in transport.urls[1]


@pytest.mark.parametrize(
    ("remaining", "prepaid", "message"),
    [(0.0, 0.0, "exhausted"), (1.0, 2.0, "prepaid balance")],
)
def test_keyed_search_fails_closed_before_paid_usage(
    remaining: float,
    prepaid: float,
    message: str,
) -> None:
    transport = _FakeTransport(
        [_preflight_response(remaining=remaining, prepaid=prepaid)]
    )
    connector = OpenAlexConnector(
        api_key="free-key",
        timeout_seconds=3,
        max_retries=0,
        min_interval_seconds=0,
        transport=transport,
    )

    with pytest.raises(SourceQuotaExhaustedError, match=message):
        asyncio.run(connector.search(SourceSearchRequest(query="shared work", limit=1)))

    assert len(transport.urls) == 1


def test_rate_limit_response_is_an_explicit_quota_failure() -> None:
    transport = _FakeTransport([_HttpResponse(429, b"{}", {})])
    connector = OpenAlexConnector(
        timeout_seconds=3,
        max_retries=0,
        min_interval_seconds=0,
        transport=transport,
    )

    with pytest.raises(SourceQuotaExhaustedError, match="allowance"):
        asyncio.run(connector.search(SourceSearchRequest(query="shared work", limit=1)))
