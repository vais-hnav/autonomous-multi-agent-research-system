"""No-spend OpenAlex works search adapter."""

import asyncio
import json
import time
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Protocol, cast
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlparse
from urllib.request import Request, urlopen

from openscholar.sources.errors import (
    InvalidSourceResponseError,
    SourceQuotaExhaustedError,
    SourceTimeoutError,
    SourceUnavailableError,
)
from openscholar.sources.provenance import FieldProvenance
from openscholar.sources.types import SourceRecord, SourceSearchRequest

type JsonObject = dict[str, object]

_MAX_RESPONSE_BYTES = 2_000_000
_ANONYMOUS_SEARCH_CAP = 50


@dataclass(frozen=True, slots=True)
class _HttpResponse:
    status: int
    body: bytes
    headers: dict[str, str]


class _HttpTransport(Protocol):
    def get(self, url: str, timeout_seconds: float) -> _HttpResponse:
        """Return one bounded HTTP response without following provider types."""

        ...


@dataclass(frozen=True, slots=True)
class _UrllibHttpTransport:
    user_agent: str = "OpenScholar/0.1 (local research learning project)"

    def get(self, url: str, timeout_seconds: float) -> _HttpResponse:
        request = Request(url, headers={"User-Agent": self.user_agent})
        try:
            with urlopen(request, timeout=timeout_seconds) as response:
                body = cast(bytes, response.read(_MAX_RESPONSE_BYTES + 1))
                status = response.status
                headers = dict(response.headers.items())
        except HTTPError as exc:
            body = exc.read(_MAX_RESPONSE_BYTES + 1)
            status = exc.code
            headers = dict(exc.headers.items())
        except URLError as exc:
            if isinstance(exc.reason, TimeoutError):
                raise TimeoutError from exc
            raise ConnectionError("Could not connect to OpenAlex") from exc

        if len(body) > _MAX_RESPONSE_BYTES:
            raise ValueError("OpenAlex response exceeded the 2 MB safety limit")
        return _HttpResponse(status=status, body=body, headers=headers)


def _json_object(body: bytes) -> JsonObject:
    try:
        value = json.loads(body)
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise InvalidSourceResponseError("OpenAlex returned invalid JSON") from exc
    if not isinstance(value, dict):
        raise InvalidSourceResponseError("OpenAlex response was not a JSON object")
    return cast(JsonObject, value)


def _openalex_id(value: object) -> str:
    if not isinstance(value, str):
        raise InvalidSourceResponseError("OpenAlex work was missing its ID")
    native_id = urlparse(value).path.rsplit("/", maxsplit=1)[-1]
    if not native_id.startswith("W") or not native_id[1:].isdigit():
        raise InvalidSourceResponseError("OpenAlex work contained an invalid ID")
    return native_id


def _optional_date(value: object) -> date | None:
    if value is None:
        return None
    if not isinstance(value, str):
        raise InvalidSourceResponseError("OpenAlex publication date was invalid")
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise InvalidSourceResponseError(
            "OpenAlex publication date was invalid"
        ) from exc


def _abstract_text(value: object) -> str | None:
    if value is None:
        return None
    if not isinstance(value, dict):
        raise InvalidSourceResponseError("OpenAlex abstract index was invalid")
    positions: dict[int, str] = {}
    for word, raw_positions in value.items():
        if not isinstance(word, str) or not isinstance(raw_positions, list):
            raise InvalidSourceResponseError("OpenAlex abstract index was invalid")
        for position in raw_positions:
            if not isinstance(position, int) or position < 0 or position in positions:
                raise InvalidSourceResponseError(
                    "OpenAlex abstract positions were invalid"
                )
            positions[position] = word
    if not positions:
        return None
    expected = set(range(max(positions) + 1))
    if set(positions) != expected:
        raise InvalidSourceResponseError("OpenAlex abstract positions were incomplete")
    abstract = " ".join(positions[position] for position in range(len(positions)))
    if len(abstract) > 10_000:
        raise InvalidSourceResponseError("OpenAlex abstract exceeded the text limit")
    return abstract


def _authors(value: object) -> tuple[str, ...]:
    if not isinstance(value, list):
        return ()
    authors: list[str] = []
    for authorship in value:
        if not isinstance(authorship, dict):
            continue
        author = authorship.get("author")
        if not isinstance(author, dict):
            continue
        name = author.get("display_name")
        if isinstance(name, str) and name.strip():
            authors.append(name)
    return tuple(authors[:100])


def _identifiers(work: JsonObject, native_id: str) -> tuple[str, ...]:
    identifiers = {f"openalex:{native_id.lower()}"}
    doi = work.get("doi")
    if isinstance(doi, str) and doi:
        identifiers.add(f"doi:{doi.removeprefix('https://doi.org/').lower()}")
    ids = work.get("ids")
    if isinstance(ids, dict):
        arxiv = ids.get("arxiv")
        if isinstance(arxiv, str) and arxiv:
            arxiv_id = urlparse(arxiv).path.rsplit("/", maxsplit=1)[-1]
            if arxiv_id:
                identifiers.add(f"arxiv:{arxiv_id.lower()}")
    return tuple(sorted(identifiers))


def _record(work: JsonObject, retrieved_at: datetime) -> SourceRecord:
    native_id = _openalex_id(work.get("id"))
    title = work.get("display_name") or work.get("title")
    if not isinstance(title, str):
        raise InvalidSourceResponseError("OpenAlex work was missing its title")
    abstract = _abstract_text(work.get("abstract_inverted_index"))
    return SourceRecord(
        connector="openalex",
        native_id=native_id,
        title=title,
        canonical_url=f"https://openalex.org/works/{native_id}",
        retrieved_at=retrieved_at,
        authors=_authors(work.get("authorships")),
        published_date=_optional_date(work.get("publication_date")),
        abstract=abstract,
        identifiers=_identifiers(work, native_id),
        field_provenance=tuple(
            FieldProvenance(field_name, "openalex", native_id)
            for field_name in (
                "title",
                "authors",
                "published_date",
                "abstract",
                "canonical_url",
            )
        ),
        access_notes=(
            "OpenAlex discovery metadata; reconstructed abstract is not claim evidence",
        ),
        permitted_evidence_tiers=(),
    )


@dataclass(slots=True)
class OpenAlexConnector:
    """Search OpenAlex with bounded caching, retries, and no-spend checks."""

    api_key: str | None = None
    base_url: str = "https://api.openalex.org"
    timeout_seconds: float = 20.0
    max_retries: int = 1
    cache_ttl_seconds: float = 300.0
    min_interval_seconds: float = 0.1
    transport: _HttpTransport = field(default_factory=_UrllibHttpTransport)
    name: str = field(default="openalex", init=False)
    _anonymous_searches: int = field(default=0, init=False)
    _cache: dict[tuple[str, int], tuple[float, tuple[SourceRecord, ...]]] = field(
        default_factory=dict, init=False
    )
    _rate_lock: asyncio.Lock = field(default_factory=asyncio.Lock, init=False)
    _last_request_started: float | None = field(default=None, init=False)

    def __post_init__(self) -> None:
        self.base_url = self.base_url.rstrip("/")
        parsed = urlparse(self.base_url)
        if parsed.scheme != "https" or not parsed.netloc:
            raise ValueError("OpenAlex base URL must be an absolute HTTPS URL")
        if self.timeout_seconds <= 0 or self.max_retries not in range(0, 3):
            raise ValueError("OpenAlex timeout/retry configuration was invalid")
        if self.cache_ttl_seconds < 0:
            raise ValueError("OpenAlex cache TTL must not be negative")
        if self.min_interval_seconds < 0:
            raise ValueError("OpenAlex request interval must not be negative")
        if self.api_key is not None:
            self.api_key = self.api_key.strip() or None

    async def _get(self, url: str) -> _HttpResponse:
        async with self._rate_lock:
            if self._last_request_started is not None:
                elapsed = time.monotonic() - self._last_request_started
                delay = self.min_interval_seconds - elapsed
                if delay > 0:
                    await asyncio.sleep(delay)
            self._last_request_started = time.monotonic()

            for attempt in range(self.max_retries + 1):
                try:
                    response = await asyncio.wait_for(
                        asyncio.to_thread(
                            self.transport.get, url, self.timeout_seconds
                        ),
                        timeout=self.timeout_seconds,
                    )
                except TimeoutError as exc:
                    if attempt == self.max_retries:
                        raise SourceTimeoutError("OpenAlex request timed out") from exc
                    await asyncio.sleep(2**attempt)
                    continue
                except (ConnectionError, OSError) as exc:
                    if attempt == self.max_retries:
                        raise SourceUnavailableError("OpenAlex is unavailable") from exc
                    await asyncio.sleep(2**attempt)
                    continue
                except ValueError as exc:
                    raise InvalidSourceResponseError(
                        "OpenAlex response was invalid"
                    ) from exc

                if response.status >= 500 and attempt < self.max_retries:
                    await asyncio.sleep(2**attempt)
                    continue
                if response.status >= 500:
                    raise SourceUnavailableError("OpenAlex server is unavailable")
                if response.status in {403, 429}:
                    raise SourceQuotaExhaustedError(
                        "OpenAlex free allowance or rate limit is exhausted"
                    )
                if response.status != 200:
                    raise InvalidSourceResponseError(
                        f"OpenAlex returned non-retryable HTTP {response.status}"
                    )
                return response
        raise AssertionError("OpenAlex retry loop ended without a result")

    async def _preflight_keyed_search(self) -> None:
        if self.api_key is None:
            if self._anonymous_searches >= _ANONYMOUS_SEARCH_CAP:
                raise SourceQuotaExhaustedError(
                    "OpenAlex anonymous local daily search cap is exhausted"
                )
            return
        query = urlencode({"api_key": self.api_key})
        response = await self._get(f"{self.base_url}/rate-limit?{query}")
        payload = _json_object(response.body)
        rate_limit = payload.get("rate_limit")
        if not isinstance(rate_limit, dict):
            raise SourceQuotaExhaustedError(
                "OpenAlex free allowance could not be established"
            )
        remaining = rate_limit.get("daily_remaining_usd")
        prepaid = rate_limit.get("prepaid_balance_usd")
        costs = rate_limit.get("endpoint_costs_usd")
        search_cost = costs.get("search") if isinstance(costs, dict) else None
        numeric = (int, float)
        if not all(
            isinstance(value, numeric) for value in (remaining, prepaid, search_cost)
        ):
            raise SourceQuotaExhaustedError(
                "OpenAlex free allowance could not be established"
            )
        if cast(float, prepaid) > 0:
            raise SourceQuotaExhaustedError(
                "OpenAlex prepaid balance is present; no-spend mode refuses keyed calls"
            )
        if cast(float, remaining) < cast(float, search_cost):
            raise SourceQuotaExhaustedError(
                "OpenAlex free daily search allowance is exhausted"
            )

    async def search(self, request: SourceSearchRequest) -> tuple[SourceRecord, ...]:
        """Return cached or live normalized works without allowing paid usage."""

        cache_key = (request.query, request.limit)
        cached = self._cache.get(cache_key)
        if cached is not None and cached[0] >= time.monotonic():
            return cached[1]

        await self._preflight_keyed_search()
        parameters = {
            "search": request.query,
            "per_page": request.limit,
            "select": (
                "id,doi,ids,display_name,publication_date,authorships,"
                "abstract_inverted_index"
            ),
        }
        if self.api_key is not None:
            parameters["api_key"] = self.api_key
        response = await self._get(f"{self.base_url}/works?{urlencode(parameters)}")
        if self.api_key is None:
            self._anonymous_searches += 1
        payload = _json_object(response.body)
        raw_results = payload.get("results")
        if not isinstance(raw_results, list):
            raise InvalidSourceResponseError("OpenAlex results were missing")
        retrieved_at = datetime.now().astimezone()
        records = tuple(
            _record(cast(JsonObject, work), retrieved_at)
            for work in raw_results[: request.limit]
            if isinstance(work, dict)
        )
        self._cache[cache_key] = (
            time.monotonic() + self.cache_ttl_seconds,
            records,
        )
        return records
