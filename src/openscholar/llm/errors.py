"""Typed failures raised across the language-model boundary."""


class LanguageModelError(Exception):
    """Base class for predictable language-model failures."""


class ModelUnavailableError(LanguageModelError):
    """The configured model could not be reached or was not available."""


class ModelTimeoutError(LanguageModelError):
    """The model did not return before the configured timeout elapsed."""


class InvalidModelOutputError(LanguageModelError):
    """The model responded, but the output did not validate against schema."""
