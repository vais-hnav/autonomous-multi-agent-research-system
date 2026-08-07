"""Interface used by application code to search one scholarly source."""

from typing import Protocol

from openscholar.sources.types import SourceRecord, SourceSearchRequest


class SourceConnector(Protocol):
    """Provider-independent contract implemented by source adapters."""

    name: str

    async def search(
        self,
        request: SourceSearchRequest,
    ) -> tuple[SourceRecord, ...]:
        """Return at most ``request.limit`` normalised source records."""

        ...
