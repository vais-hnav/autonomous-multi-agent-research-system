"""Validated values that cross the language-model boundary."""

from pydantic import BaseModel, ConfigDict, Field


class ModelRequest(BaseModel):
    """Prompts supplied to a language model for one bounded call."""

    model_config = ConfigDict(frozen=True)

    system_prompt: str = Field(min_length=1)
    user_prompt: str = Field(min_length=1)


class ModelMetadata(BaseModel):
    """Identity of the provider and model that produced a response."""

    model_config = ConfigDict(frozen=True)

    provider: str = Field(min_length=1)
    model: str = Field(min_length=1)
    digest: str | None = None
    context_window: int | None = Field(default=None, ge=2_048)
    max_output_tokens: int | None = Field(default=None, ge=1)
    thinking_enabled: bool | None = None
    temperature: float | None = Field(default=None, ge=0)
    timeout_seconds: float | None = Field(default=None, gt=0)
    total_duration_ns: int | None = Field(default=None, ge=0)
    load_duration_ns: int | None = Field(default=None, ge=0)
    prompt_tokens: int | None = Field(default=None, ge=0)
    completion_tokens: int | None = Field(default=None, ge=0)
    completion_duration_ns: int | None = Field(default=None, ge=0)


class StructuredModelResponse[OutputT: BaseModel](BaseModel):
    """Validated model output paired with reproducibility metadata."""

    model_config = ConfigDict(frozen=True)

    output: OutputT
    metadata: ModelMetadata
