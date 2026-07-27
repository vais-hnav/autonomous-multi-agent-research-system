"""Helpers for bounded schema repair at the language-model boundary."""

from openscholar.llm.errors import InvalidModelOutputError
from openscholar.llm.protocol import LanguageModel, OutputT
from openscholar.llm.types import ModelRequest, StructuredModelResponse

_REPAIR_SUFFIX = (
    "The previous answer did not match the required schema. "
    "Return only a corrected answer that validates against the schema."
)


async def generate_structured_with_repair(
    model: LanguageModel,
    request: ModelRequest,
    output_schema: type[OutputT],
) -> StructuredModelResponse[OutputT]:
    """Request structured output and allow one schema repair attempt."""

    try:
        return await model.generate_structured(request, output_schema)
    except InvalidModelOutputError as first_error:
        repaired_request = request.model_copy(
            update={
                "system_prompt": "\n\n".join(
                    [request.system_prompt, _REPAIR_SUFFIX, str(first_error)]
                )
            },
        )

        try:
            return await model.generate_structured(repaired_request, output_schema)
        except InvalidModelOutputError as second_error:
            msg = "Model output remained invalid after one repair attempt"
            raise InvalidModelOutputError(msg) from second_error
