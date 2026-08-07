"""Validated values that cross the scholarly source boundary."""

from dataclasses import dataclass
from datetime import date, datetime
from hashlib import sha256
from urllib.parse import urlparse

from openscholar.sources.provenance import FieldProvenance


def _require_non_blank(value: str, field_name: str) -> str:
    normalised = value.strip()
    if not normalised:
        msg = f"{field_name} must not be blank"
        raise ValueError(msg)
    return normalised


def _require_max_length(value: str, field_name: str, maximum: int) -> str:
    if len(value) > maximum:
        msg = f"{field_name} must contain at most {maximum} characters"
        raise ValueError(msg)
    return value


def _build_source_id(connector: str, native_id: str) -> str:
    identity = f"{connector}:{native_id}".encode()
    return f"src_{sha256(identity).hexdigest()[:16]}"


@dataclass(frozen=True, slots=True)
class SourceSearchRequest:
    """One bounded query sent to one scholarly source connector."""

    query: str
    limit: int

    def __post_init__(self) -> None:
        query = _require_max_length(
            _require_non_blank(self.query, "query"), "query", 500
        )
        object.__setattr__(self, "query", query)
        if not 1 <= self.limit <= 8:
            msg = "limit must be between 1 and 8"
            raise ValueError(msg)


@dataclass(frozen=True, slots=True)
class SourceRecord:
    """Normalised scholarly metadata and optional abstract text."""

    connector: str
    native_id: str
    title: str
    canonical_url: str
    retrieved_at: datetime
    authors: tuple[str, ...] = ()
    published_date: date | None = None
    abstract: str | None = None
    identifiers: tuple[str, ...] = ()
    field_provenance: tuple[FieldProvenance, ...] = ()
    access_notes: tuple[str, ...] = ()
    permitted_evidence_tiers: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        connector = _require_non_blank(self.connector, "connector").lower()
        native_id = _require_max_length(
            _require_non_blank(self.native_id, "native_id"), "native_id", 200
        )
        title = _require_max_length(
            _require_non_blank(self.title, "title"), "title", 500
        )
        canonical_url = _require_max_length(
            _require_non_blank(self.canonical_url, "canonical_url"),
            "canonical_url",
            2_048,
        )
        parsed_url = urlparse(canonical_url)
        if parsed_url.scheme not in {"http", "https"} or not parsed_url.netloc:
            msg = "canonical_url must be an absolute HTTP or HTTPS URL"
            raise ValueError(msg)
        if self.retrieved_at.utcoffset() is None:
            msg = "retrieved_at must include a timezone"
            raise ValueError(msg)

        if len(self.authors) > 100:
            msg = "authors must contain at most 100 names"
            raise ValueError(msg)
        authors = tuple(
            _require_max_length(_require_non_blank(author, "author"), "author", 300)
            for author in self.authors
        )
        abstract = (
            _require_max_length(
                _require_non_blank(self.abstract, "abstract"), "abstract", 10_000
            )
            if self.abstract is not None
            else None
        )
        identifiers = tuple(
            _require_max_length(
                _require_non_blank(identifier, "identifier").lower(),
                "identifier",
                500,
            )
            for identifier in self.identifiers
        )
        if len(set(identifiers)) != len(identifiers):
            msg = "identifiers must be unique"
            raise ValueError(msg)
        access_notes = tuple(
            _require_max_length(
                _require_non_blank(note, "access_note"), "access_note", 500
            )
            for note in self.access_notes
        )
        permitted_evidence_tiers = tuple(
            _require_non_blank(tier, "permitted_evidence_tier").lower()
            for tier in self.permitted_evidence_tiers
        )

        object.__setattr__(self, "connector", connector)
        object.__setattr__(self, "native_id", native_id)
        object.__setattr__(self, "title", title)
        object.__setattr__(self, "canonical_url", canonical_url)
        object.__setattr__(self, "authors", authors)
        object.__setattr__(self, "abstract", abstract)
        object.__setattr__(self, "identifiers", identifiers)
        object.__setattr__(self, "access_notes", access_notes)
        object.__setattr__(self, "permitted_evidence_tiers", permitted_evidence_tiers)

    @property
    def source_id(self) -> str:
        """Return a stable ID derived only from connector and native identity."""

        if self.identifiers:
            identity = min(self.identifiers)
            return _build_source_id("identifier", identity)
        return _build_source_id(self.connector, self.native_id)
