"""Interface used by application code to request structured model output."""

from typing import Protocol, TypeVar

from pydantic import BaseModel

from openscholar.llm.types import ModelRequest, StructuredModelResponse

OutputT = TypeVar("OutputT", bound=BaseModel)


class LanguageModel(Protocol):
    """Provider-independent contract implemented by local model adapters."""

    async def generate_structured(
        self,
        request: ModelRequest,
        output_schema: type[OutputT],
    ) -> StructuredModelResponse[OutputT]:
        """Generate output that has been validated against ``output_schema``."""

        ...
