"""Provider-independent scholarly source boundary."""

from openscholar.sources.arxiv import ArxivConnector
from openscholar.sources.discovery import (
    MultiSourceSearchResult,
    SourceWarning,
    search_connectors,
)
from openscholar.sources.errors import (
    InvalidSourceResponseError,
    SourceConnectorError,
    SourceQuotaExhaustedError,
    SourceTimeoutError,
    SourceUnavailableError,
)
from openscholar.sources.fake import FakeSourceConnector
from openscholar.sources.identity import CanonicalSource, merge_source_records
from openscholar.sources.openalex import OpenAlexConnector
from openscholar.sources.protocol import SourceConnector
from openscholar.sources.provenance import FieldProvenance
from openscholar.sources.types import SourceRecord, SourceSearchRequest

__all__ = [
    "ArxivConnector",
    "CanonicalSource",
    "FakeSourceConnector",
    "FieldProvenance",
    "InvalidSourceResponseError",
    "MultiSourceSearchResult",
    "OpenAlexConnector",
    "SourceConnector",
    "SourceConnectorError",
    "SourceQuotaExhaustedError",
    "SourceRecord",
    "SourceSearchRequest",
    "SourceTimeoutError",
    "SourceUnavailableError",
    "SourceWarning",
    "merge_source_records",
    "search_connectors",
]
