"""Offline language-model fake for tests and learning examples."""

from dataclasses import dataclass, field

from pydantic import ValidationError

from openscholar.llm.errors import InvalidModelOutputError
from openscholar.llm.protocol import OutputT
from openscholar.llm.types import ModelMetadata, ModelRequest, StructuredModelResponse

ScriptedResponse = str | Exception


@dataclass(slots=True)
class FakeLanguageModel:
    """Return scripted JSON responses without calling a real model."""

    responses: list[ScriptedResponse]
    requests: list[ModelRequest] = field(default_factory=list, init=False)

    async def generate_structured(
        self,
        request: ModelRequest,
        output_schema: type[OutputT],
    ) -> StructuredModelResponse[OutputT]:
        """Validate and return the next scripted response."""

        if not self.responses:
            msg = "FakeLanguageModel has no scripted response remaining"
            raise AssertionError(msg)

        self.requests.append(request)
        scripted_response = self.responses.pop(0)
        if isinstance(scripted_response, Exception):
            raise scripted_response

        try:
            output = output_schema.model_validate_json(scripted_response)
        except ValidationError as exc:
            msg = "Scripted fake response did not match the requested schema"
            raise InvalidModelOutputError(msg) from exc
        return StructuredModelResponse[OutputT](
            output=output,
            metadata=ModelMetadata(provider="fake", model="scripted-test-model"),
        )
