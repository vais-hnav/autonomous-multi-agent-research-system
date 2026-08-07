"""Recoverable search across multiple scholarly connectors."""

from dataclasses import dataclass

from openscholar.sources.errors import SourceConnectorError
from openscholar.sources.protocol import SourceConnector
from openscholar.sources.types import SourceRecord, SourceSearchRequest


@dataclass(frozen=True, slots=True)
class SourceWarning:
    """Visible non-terminal failure from one connector."""

    connector: str
    error_type: str
    message: str


@dataclass(frozen=True, slots=True)
class MultiSourceSearchResult:
    """Partial records and explicit connector warnings."""

    records: tuple[SourceRecord, ...]
    warnings: tuple[SourceWarning, ...]


async def search_connectors(
    connectors: tuple[SourceConnector, ...],
    request: SourceSearchRequest,
) -> MultiSourceSearchResult:
    """Search each connector while preserving recoverable partial results."""

    records: list[SourceRecord] = []
    warnings: list[SourceWarning] = []
    for connector in connectors:
        try:
            records.extend(await connector.search(request))
        except SourceConnectorError as exc:
            warnings.append(
                SourceWarning(
                    connector=connector.name,
                    error_type=type(exc).__name__,
                    message=str(exc),
                )
            )
    return MultiSourceSearchResult(tuple(records), tuple(warnings))
