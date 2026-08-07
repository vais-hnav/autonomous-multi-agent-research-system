"""Tests for exact-identifier cross-source deduplication."""

from datetime import UTC, datetime

from openscholar.sources import FieldProvenance, SourceRecord, merge_source_records


def _record(connector: str) -> SourceRecord:
    native_id = "2501.12345" if connector == "arxiv" else "W1234567890"
    return SourceRecord(
        connector=connector,
        native_id=native_id,
        title="A Shared Scholarly Work",
        canonical_url=(
            "https://arxiv.org/abs/2501.12345"
            if connector == "arxiv"
            else "https://openalex.org/works/W1234567890"
        ),
        retrieved_at=datetime(2026, 8, 5, tzinfo=UTC),
        abstract="The authors report a shared result.",
        identifiers=(
            "arxiv:2501.12345",
            "doi:10.1234/example",
            *(() if connector == "arxiv" else ("openalex:w1234567890",)),
        ),
        field_provenance=(FieldProvenance("title", connector, native_id),),
        access_notes=(f"Metadata supplied by {connector}",),
    )


def test_exact_doi_or_arxiv_aliases_merge_and_preserve_both_records() -> None:
    merged = merge_source_records((_record("openalex"), _record("arxiv")))

    assert len(merged) == 1
    source = merged[0]
    assert source.aliases == (
        "doi:10.1234/example",
        "arxiv:2501.12345",
        "openalex:w1234567890",
    )
    assert source.contributing_records == (
        ("arxiv", "2501.12345"),
        ("openalex", "W1234567890"),
    )
    assert {item.connector for item in source.field_provenance} == {
        "arxiv",
        "openalex",
    }


def test_title_similarity_alone_does_not_merge_records() -> None:
    first = _record("arxiv")
    second = SourceRecord(
        connector="openalex",
        native_id="W9999999999",
        title=first.title,
        canonical_url="https://openalex.org/works/W9999999999",
        retrieved_at=first.retrieved_at,
        identifiers=("openalex:w9999999999",),
    )

    assert len(merge_source_records((first, second))) == 2
