"""Local model profiles and deterministic memory-based selection."""

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field


class ModelProfileName(StrEnum):
    """Names of the supported local model profiles."""

    LIGHTWEIGHT = "lightweight"
    DEFAULT = "default"
    STRONG = "strong"


class ModelProfile(BaseModel):
    """A conservative local-model configuration for one memory tier."""

    model_config = ConfigDict(frozen=True)

    name: ModelProfileName
    minimum_memory_gib: int = Field(ge=1)
    model: str = Field(min_length=1)
    context_window: int = Field(ge=2_048)


MODEL_PROFILES: dict[ModelProfileName, ModelProfile] = {
    ModelProfileName.LIGHTWEIGHT: ModelProfile(
        name=ModelProfileName.LIGHTWEIGHT,
        minimum_memory_gib=8,
        model="qwen3.5:4b-q4_K_M",
        context_window=8_192,
    ),
    ModelProfileName.DEFAULT: ModelProfile(
        name=ModelProfileName.DEFAULT,
        minimum_memory_gib=16,
        model="qwen3.5:9b-q4_K_M",
        context_window=16_384,
    ),
    ModelProfileName.STRONG: ModelProfile(
        name=ModelProfileName.STRONG,
        minimum_memory_gib=32,
        model="qwen3.5:27b-q4_K_M",
        context_window=16_384,
    ),
}


def select_model_profile(total_memory_bytes: int) -> ModelProfile:
    """Select the strongest supported profile from physical system memory."""

    memory_gib = total_memory_bytes / (1024**3)
    if memory_gib >= MODEL_PROFILES[ModelProfileName.STRONG].minimum_memory_gib:
        return MODEL_PROFILES[ModelProfileName.STRONG]
    if memory_gib >= MODEL_PROFILES[ModelProfileName.DEFAULT].minimum_memory_gib:
        return MODEL_PROFILES[ModelProfileName.DEFAULT]
    return MODEL_PROFILES[ModelProfileName.LIGHTWEIGHT]
