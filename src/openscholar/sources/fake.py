"""Offline scholarly source fake for contract tests."""

from dataclasses import dataclass, field

from openscholar.sources.types import SourceRecord, SourceSearchRequest

type ScriptedSourceResponse = tuple[SourceRecord, ...] | Exception


@dataclass(slots=True)
class FakeSourceConnector:
    """Return scripted normalised records without using a network."""

    name: str
    responses: list[ScriptedSourceResponse]
    requests: list[SourceSearchRequest] = field(default_factory=list, init=False)

    async def search(
        self,
        request: SourceSearchRequest,
    ) -> tuple[SourceRecord, ...]:
        """Return the next bounded scripted response."""

        if not self.responses:
            msg = "FakeSourceConnector has no scripted response remaining"
            raise AssertionError(msg)

        self.requests.append(request)
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        if len(response) > request.limit:
            msg = "Scripted source response exceeded the requested limit"
            raise AssertionError(msg)
        if any(record.connector != self.name for record in response):
            msg = "Scripted source response used a different connector name"
            raise AssertionError(msg)
        return response
