"""Tests for normalised scholarly source values."""

from datetime import UTC, datetime

import pytest

from openscholar.sources import SourceRecord, SourceSearchRequest


def _record(*, native_id: str = "2501.12345") -> SourceRecord:
    return SourceRecord(
        connector="arxiv",
        native_id=native_id,
        title="A Small Research Result",
        canonical_url=f"https://arxiv.org/abs/{native_id}",
        retrieved_at=datetime(2026, 7, 27, tzinfo=UTC),
        authors=("Ada Researcher",),
        abstract="The authors report a bounded result.",
    )


def test_source_id_is_stable_for_the_same_native_identity() -> None:
    assert _record().source_id == _record().source_id
    assert _record().source_id != _record(native_id="2501.99999").source_id


def test_source_record_normalises_safe_text_fields() -> None:
    record = SourceRecord(
        connector=" ARXIV ",
        native_id=" 2501.12345 ",
        title=" A Small Research Result ",
        canonical_url="https://arxiv.org/abs/2501.12345",
        retrieved_at=datetime(2026, 7, 27, tzinfo=UTC),
        authors=(" Ada Researcher ",),
        abstract=" The authors report a bounded result. ",
    )

    assert record.connector == "arxiv"
    assert record.native_id == "2501.12345"
    assert record.title == "A Small Research Result"
    assert record.authors == ("Ada Researcher",)
    assert record.abstract == "The authors report a bounded result."


@pytest.mark.parametrize(
    ("field_name", "field_value"),
    [
        ("title", ""),
        ("canonical_url", "not-a-url"),
    ],
)
def test_source_record_rejects_invalid_required_fields(
    field_name: str,
    field_value: str,
) -> None:
    values = {
        "connector": "arxiv",
        "native_id": "2501.12345",
        "title": "A title",
        "canonical_url": "https://arxiv.org/abs/2501.12345",
        "retrieved_at": datetime(2026, 7, 27, tzinfo=UTC),
    }
    values[field_name] = field_value

    with pytest.raises(ValueError):
        SourceRecord(**values)  # type: ignore[arg-type]


def test_source_record_rejects_retrieval_time_without_timezone() -> None:
    with pytest.raises(ValueError, match="timezone"):
        SourceRecord(
            connector="arxiv",
            native_id="2501.12345",
            title="A title",
            canonical_url="https://arxiv.org/abs/2501.12345",
            retrieved_at=datetime(2026, 7, 27),
        )


@pytest.mark.parametrize("limit", [0, 9])
def test_source_search_request_enforces_milestone_limit(limit: int) -> None:
    with pytest.raises(ValueError, match="between 1 and 8"):
        SourceSearchRequest(query="retrieval augmented generation", limit=limit)


def test_source_search_request_rejects_unbounded_query_text() -> None:
    with pytest.raises(ValueError, match="at most 500"):
        SourceSearchRequest(query="x" * 501, limit=3)
