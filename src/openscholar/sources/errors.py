"""Typed failures raised by scholarly source connectors."""


class SourceConnectorError(Exception):
    """Base class for predictable scholarly source failures."""


class SourceUnavailableError(SourceConnectorError):
    """The scholarly source could not be reached."""


class SourceTimeoutError(SourceConnectorError):
    """The scholarly source did not respond before the timeout."""


class InvalidSourceResponseError(SourceConnectorError):
    """The source responded, but its payload was invalid or unsafe."""


class SourceQuotaExhaustedError(SourceConnectorError):
    """A connector stopped before free allowance could become paid usage."""
