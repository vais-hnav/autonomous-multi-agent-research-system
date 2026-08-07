"""Bounded arXiv Atom API adapter."""

import asyncio
import re
import time
import xml.etree.ElementTree as ElementTree
from dataclasses import dataclass, field
from datetime import datetime
from typing import Protocol, cast
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlparse
from urllib.request import Request, urlopen

from openscholar.sources.errors import (
    InvalidSourceResponseError,
    SourceTimeoutError,
    SourceUnavailableError,
)
from openscholar.sources.provenance import FieldProvenance
from openscholar.sources.types import SourceRecord, SourceSearchRequest

_ATOM_NAMESPACE = "http://www.w3.org/2005/Atom"
_ARXIV_NAMESPACE = "http://arxiv.org/schemas/atom"
_MAX_RESPONSE_BYTES = 2_000_000
_VERSION_SUFFIX = re.compile(r"v\d+$")


class _ByteTransport(Protocol):
    """Small synchronous HTTP seam used inside the arXiv adapter."""

    def request_bytes(self, url: str, timeout_seconds: float) -> bytes:
        """Return one bounded response body."""

        ...


@dataclass(frozen=True, slots=True)
class _UrllibByteTransport:
    """Standard-library HTTP transport run in a worker thread."""

    user_agent: str = "OpenScholar/0.1 (local research learning project)"

    def request_bytes(self, url: str, timeout_seconds: float) -> bytes:
        request = Request(url, headers={"User-Agent": self.user_agent})
        try:
            with urlopen(request, timeout=timeout_seconds) as response:
                body = cast(bytes, response.read(_MAX_RESPONSE_BYTES + 1))
        except HTTPError as exc:
            msg = f"arXiv returned HTTP {exc.code}"
            raise ConnectionError(msg) from exc
        except URLError as exc:
            if isinstance(exc.reason, TimeoutError):
                raise TimeoutError from exc
            msg = f"Could not connect to arXiv: {exc.reason}"
            raise ConnectionError(msg) from exc

        if len(body) > _MAX_RESPONSE_BYTES:
            msg = "arXiv response exceeded the 2 MB safety limit"
            raise ValueError(msg)
        return body


def _normalise_feed_text(value: str) -> str:
    return " ".join(value.split())


def _required_text(entry: ElementTree.Element, tag: str) -> str:
    element = entry.find(f"{{{_ATOM_NAMESPACE}}}{tag}")
    if element is None or element.text is None:
        msg = f"arXiv entry was missing {tag}"
        raise InvalidSourceResponseError(msg)
    value = _normalise_feed_text(element.text)
    if not value:
        msg = f"arXiv entry contained a blank {tag}"
        raise InvalidSourceResponseError(msg)
    return value


def _native_id(entry_url: str) -> str:
    path = urlparse(entry_url).path
    marker = "/abs/"
    if marker not in path:
        msg = "arXiv entry ID was not an abstract URL"
        raise InvalidSourceResponseError(msg)
    native_id = _VERSION_SUFFIX.sub("", path.split(marker, maxsplit=1)[1])
    if not native_id:
        msg = "arXiv entry ID did not contain a native ID"
        raise InvalidSourceResponseError(msg)
    return native_id


def _parse_published(value: str) -> datetime:
    try:
        published = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        msg = "arXiv entry contained an invalid publication timestamp"
        raise InvalidSourceResponseError(msg) from exc
    if published.utcoffset() is None:
        msg = "arXiv publication timestamp did not include a timezone"
        raise InvalidSourceResponseError(msg)
    return published


def _parse_feed(
    body: bytes,
    retrieved_at: datetime,
    limit: int,
) -> tuple[SourceRecord, ...]:
    try:
        root = ElementTree.fromstring(body)
    except ElementTree.ParseError as exc:
        msg = "arXiv returned invalid Atom XML"
        raise InvalidSourceResponseError(msg) from exc

    records: list[SourceRecord] = []
    for entry in root.findall(f"{{{_ATOM_NAMESPACE}}}entry")[:limit]:
        entry_url = _required_text(entry, "id")
        native_id = _native_id(entry_url)
        published = _parse_published(_required_text(entry, "published"))
        doi_element = entry.find(f"{{{_ARXIV_NAMESPACE}}}doi")
        doi = (
            _normalise_feed_text(doi_element.text).lower()
            if doi_element is not None and doi_element.text
            else None
        )
        authors = tuple(
            _normalise_feed_text(author.text)
            for author in entry.findall(
                f"{{{_ATOM_NAMESPACE}}}author/{{{_ATOM_NAMESPACE}}}name"
            )
            if author.text and _normalise_feed_text(author.text)
        )
        records.append(
            SourceRecord(
                connector="arxiv",
                native_id=native_id,
                title=_required_text(entry, "title"),
                canonical_url=f"https://arxiv.org/abs/{native_id}",
                retrieved_at=retrieved_at,
                authors=authors,
                published_date=published.date(),
                abstract=_required_text(entry, "summary"),
                identifiers=tuple(
                    identifier
                    for identifier in (
                        f"arxiv:{native_id}",
                        f"doi:{doi}" if doi else None,
                    )
                    if identifier is not None
                ),
                field_provenance=tuple(
                    FieldProvenance(field_name, "arxiv", native_id)
                    for field_name in (
                        "title",
                        "authors",
                        "published_date",
                        "abstract",
                        "canonical_url",
                    )
                ),
                access_notes=(
                    "arXiv metadata and labelled abstract; no full text fetched",
                ),
                permitted_evidence_tiers=("abstract",),
            )
        )
    return tuple(records)


@dataclass(slots=True)
class ArxivConnector:
    """Search arXiv and return provider-independent source records."""

    base_url: str = "https://export.arxiv.org/api/query"
    timeout_seconds: float = 20.0
    max_retries: int = 1
    cache_ttl_seconds: float = 300.0
    min_interval_seconds: float = 3.0
    transport: _ByteTransport = field(default_factory=_UrllibByteTransport)
    name: str = field(default="arxiv", init=False)
    _cache: dict[tuple[str, int], tuple[float, tuple[SourceRecord, ...]]] = field(
        default_factory=dict, init=False
    )
    _rate_lock: asyncio.Lock = field(default_factory=asyncio.Lock, init=False)
    _last_request_started: float | None = field(default=None, init=False)

    def __post_init__(self) -> None:
        self.base_url = self.base_url.rstrip("?")
        parsed_url = urlparse(self.base_url)
        if parsed_url.scheme != "https" or not parsed_url.netloc:
            msg = "arXiv base URL must be an absolute HTTPS URL"
            raise ValueError(msg)
        if self.timeout_seconds <= 0:
            msg = "arXiv timeout must be greater than zero"
            raise ValueError(msg)
        if self.max_retries not in range(0, 3):
            msg = "arXiv retries must be between zero and two"
            raise ValueError(msg)
        if self.cache_ttl_seconds < 0 or self.min_interval_seconds < 0:
            msg = "arXiv cache TTL and request interval must not be negative"
            raise ValueError(msg)

    async def search(
        self,
        request: SourceSearchRequest,
    ) -> tuple[SourceRecord, ...]:
        """Run one bounded arXiv relevance search."""

        query_string = urlencode(
            {
                "search_query": f"all:{request.query}",
                "start": 0,
                "max_results": request.limit,
                "sortBy": "relevance",
                "sortOrder": "descending",
            }
        )
        url = f"{self.base_url}?{query_string}"
        cache_key = (request.query, request.limit)
        cached = self._cache.get(cache_key)
        if cached is not None and cached[0] >= time.monotonic():
            return cached[1]

        async with self._rate_lock:
            cached = self._cache.get(cache_key)
            if cached is not None and cached[0] >= time.monotonic():
                return cached[1]
            if self._last_request_started is not None:
                elapsed = time.monotonic() - self._last_request_started
                delay = self.min_interval_seconds - elapsed
                if delay > 0:
                    await asyncio.sleep(delay)
            self._last_request_started = time.monotonic()

            body: bytes | None = None
            for attempt in range(self.max_retries + 1):
                try:
                    body = await asyncio.wait_for(
                        asyncio.to_thread(
                            self.transport.request_bytes,
                            url,
                            self.timeout_seconds,
                        ),
                        timeout=self.timeout_seconds,
                    )
                    break
                except TimeoutError as exc:
                    if attempt == self.max_retries:
                        msg = (
                            "arXiv call exceeded the "
                            f"{self.timeout_seconds:g}-second timeout"
                        )
                        raise SourceTimeoutError(msg) from exc
                    await asyncio.sleep(2**attempt)
                except (ConnectionError, OSError) as exc:
                    if attempt == self.max_retries:
                        raise SourceUnavailableError("arXiv is unavailable") from exc
                    await asyncio.sleep(2**attempt)
                except (UnicodeError, ValueError) as exc:
                    raise InvalidSourceResponseError(
                        "arXiv response was invalid"
                    ) from exc
            if body is None:
                raise AssertionError("arXiv retry loop ended without a response")

            try:
                records = _parse_feed(
                    body,
                    datetime.now().astimezone(),
                    request.limit,
                )
            except InvalidSourceResponseError:
                raise
            except ValueError as exc:
                raise InvalidSourceResponseError(
                    "arXiv entry violated the normalised source contract"
                ) from exc
            self._cache[cache_key] = (
                time.monotonic() + self.cache_ttl_seconds,
                records,
            )
            return records
