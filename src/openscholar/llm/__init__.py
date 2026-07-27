"""Provider-independent language-model boundary."""

from openscholar.llm.errors import (
    InvalidModelOutputError,
    LanguageModelError,
    ModelTimeoutError,
    ModelUnavailableError,
)
from openscholar.llm.fake import FakeLanguageModel
from openscholar.llm.ollama import OllamaLanguageModel
from openscholar.llm.profiles import ModelProfile, ModelProfileName
from openscholar.llm.protocol import LanguageModel
from openscholar.llm.repair import generate_structured_with_repair
from openscholar.llm.types import ModelMetadata, ModelRequest, StructuredModelResponse

__all__ = [
    "FakeLanguageModel",
    "InvalidModelOutputError",
    "LanguageModel",
    "LanguageModelError",
    "ModelMetadata",
    "ModelProfile",
    "ModelProfileName",
    "ModelRequest",
    "ModelTimeoutError",
    "ModelUnavailableError",
    "OllamaLanguageModel",
    "StructuredModelResponse",
    "generate_structured_with_repair",
]
