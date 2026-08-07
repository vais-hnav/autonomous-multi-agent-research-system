"""Deterministic cross-connector identity and deduplication."""

from dataclasses import dataclass
from datetime import date, datetime
from hashlib import sha256

from openscholar.sources.provenance import FieldProvenance
from openscholar.sources.types import SourceRecord


def _identifier_rank(identifier: str) -> tuple[int, str]:
    prefix = identifier.partition(":")[0]
    ranks = {"doi": 0, "arxiv": 1, "openalex": 2}
    return (ranks.get(prefix, 99), identifier)


def _canonical_source_id(identifiers: tuple[str, ...]) -> str:
    identity = min(identifiers, key=_identifier_rank)
    return f"src_{sha256(identity.encode()).hexdigest()[:16]}"


@dataclass(frozen=True, slots=True)
class CanonicalSource:
    """One logical work merged from one or more connector records."""

    source_id: str
    aliases: tuple[str, ...]
    title: str
    canonical_url: str
    retrieved_at: datetime
    authors: tuple[str, ...]
    published_date: date | None
    abstract: str | None
    contributing_records: tuple[tuple[str, str], ...]
    field_provenance: tuple[FieldProvenance, ...]
    access_notes: tuple[str, ...]


def _connected_groups(records: tuple[SourceRecord, ...]) -> list[list[SourceRecord]]:
    groups: list[list[SourceRecord]] = []
    for record in records:
        record_ids = set(record.identifiers)
        matching = [
            group
            for group in groups
            if record_ids.intersection(
                identifier for member in group for identifier in member.identifiers
            )
        ]
        if not matching:
            groups.append([record])
            continue
        primary = matching[0]
        primary.append(record)
        for extra in matching[1:]:
            primary.extend(extra)
            groups.remove(extra)
    return groups


def merge_source_records(
    records: tuple[SourceRecord, ...],
) -> tuple[CanonicalSource, ...]:
    """Merge only records sharing an exact canonical identifier."""

    merged: list[CanonicalSource] = []
    for group in _connected_groups(records):
        ordered = sorted(
            group, key=lambda item: (item.connector != "arxiv", item.connector)
        )
        primary = ordered[0]
        aliases = tuple(
            sorted(
                {identifier for record in group for identifier in record.identifiers},
                key=_identifier_rank,
            )
        )
        if not aliases:
            aliases = tuple(
                sorted(f"{record.connector}:{record.native_id}" for record in group)
            )
        abstract_record = next(
            (record for record in ordered if record.abstract is not None),
            primary,
        )
        author_record = next((record for record in ordered if record.authors), primary)
        date_record = next(
            (record for record in ordered if record.published_date is not None),
            primary,
        )
        merged.append(
            CanonicalSource(
                source_id=_canonical_source_id(aliases),
                aliases=aliases,
                title=primary.title,
                canonical_url=primary.canonical_url,
                retrieved_at=max(record.retrieved_at for record in group),
                authors=author_record.authors,
                published_date=date_record.published_date,
                abstract=abstract_record.abstract,
                contributing_records=tuple(
                    (record.connector, record.native_id) for record in ordered
                ),
                field_provenance=tuple(
                    provenance
                    for record in ordered
                    for provenance in record.field_provenance
                ),
                access_notes=tuple(
                    dict.fromkeys(
                        note for record in ordered for note in record.access_notes
                    )
                ),
            )
        )
    return tuple(merged)
