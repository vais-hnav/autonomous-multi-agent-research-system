"""Provider-independent metadata provenance values."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class FieldProvenance:
    """Identify the connector record that supplied one normalized field."""

    field_name: str
    connector: str
    native_id: str

    def __post_init__(self) -> None:
        for field_name, value in (
            ("field_name", self.field_name),
            ("connector", self.connector),
            ("native_id", self.native_id),
        ):
            if not value.strip():
                msg = f"{field_name} must not be blank"
                raise ValueError(msg)
