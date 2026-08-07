"""Validated values for the first evidence-to-report slice."""

from dataclasses import dataclass
from enum import StrEnum
from hashlib import sha256

from pydantic import BaseModel, ConfigDict, Field, field_validator

from openscholar.llm.types import ModelMetadata
from openscholar.sources.types import SourceRecord


def _normalise_question(value: str) -> str:
    normalised = " ".join(value.split())
    if not normalised:
        msg = "question must not be blank"
        raise ValueError(msg)
    if len(normalised) > 500:
        msg = "question must contain at most 500 characters"
        raise ValueError(msg)
    return normalised


@dataclass(frozen=True, slots=True)
class EvidenceSliceRequest:
    """One focused question and one to three deterministic source queries."""

    question: str
    queries: tuple[str, ...]

    def __post_init__(self) -> None:
        object.__setattr__(self, "question", _normalise_question(self.question))
        if not 1 <= len(self.queries) <= 3:
            msg = "queries must contain between 1 and 3 values"
            raise ValueError(msg)
        normalised_queries = tuple(_normalise_question(query) for query in self.queries)
        if len(set(normalised_queries)) != len(normalised_queries):
            msg = "queries must be unique"
            raise ValueError(msg)
        object.__setattr__(self, "queries", normalised_queries)


@dataclass(frozen=True, slots=True)
class AbstractEvidence:
    """One exact, labelled abstract passage allowed as model evidence."""

    source_id: str
    text: str
    tier: str = "abstract"

    def __post_init__(self) -> None:
        if not self.source_id.startswith("src_"):
            msg = "source_id must be a stable OpenScholar source ID"
            raise ValueError(msg)
        if not self.text:
            msg = "abstract evidence text must not be blank"
            raise ValueError(msg)

    @property
    def evidence_id(self) -> str:
        """Derive passage identity from the source, tier, and exact text."""

        identity = f"{self.source_id}:{self.tier}:{self.text}".encode()
        return f"evd_{sha256(identity).hexdigest()[:16]}"

    @classmethod
    def from_source(cls, source: SourceRecord) -> "AbstractEvidence":
        """Create evidence only when the source contains a stored abstract."""

        if source.abstract is None:
            msg = "abstract evidence requires a source abstract"
            raise ValueError(msg)
        return cls(
            source_id=source.source_id,
            text=source.abstract,
        )


class DraftFinding(BaseModel):
    """One model-proposed statement grounded in allow-listed evidence IDs."""

    model_config = ConfigDict(frozen=True)

    statement: str = Field(min_length=1, max_length=1_000)
    evidence_ids: tuple[str, ...] = Field(min_length=1, max_length=3)

    @field_validator("statement")
    @classmethod
    def normalise_statement(cls, value: str) -> str:
        """Reject blank-after-trimming model statements."""

        normalised = " ".join(value.split())
        if not normalised:
            raise ValueError("statement must not be blank")
        return normalised

    @field_validator("evidence_ids")
    @classmethod
    def require_unique_evidence_ids(cls, value: tuple[str, ...]) -> tuple[str, ...]:
        """Keep one explicit reference to each cited passage."""

        if len(set(value)) != len(value):
            raise ValueError("evidence_ids must be unique")
        return value


class DraftBrief(BaseModel):
    """Structured model output; it is unverified until the citation gate passes."""

    model_config = ConfigDict(frozen=True)

    title: str = Field(min_length=1, max_length=200)
    findings: tuple[DraftFinding, ...] = Field(min_length=1, max_length=8)
    limitations: tuple[str, ...] = Field(min_length=1, max_length=5)

    @field_validator("title")
    @classmethod
    def normalise_title(cls, value: str) -> str:
        """Normalise a display title without inventing content."""

        normalised = " ".join(value.split())
        if not normalised:
            raise ValueError("title must not be blank")
        return normalised

    @field_validator("limitations")
    @classmethod
    def normalise_limitations(cls, value: tuple[str, ...]) -> tuple[str, ...]:
        """Require visible, non-empty evidence limitations."""

        normalised = tuple(" ".join(item.split()) for item in value)
        if any(not item for item in normalised):
            raise ValueError("limitations must not contain blank values")
        return normalised


@dataclass(frozen=True, slots=True)
class VerifiedCitation:
    """A model-selected ID resolved to an exact stored passage."""

    number: int
    evidence_id: str
    source_id: str
    excerpt: str


@dataclass(frozen=True, slots=True)
class VerifiedReport:
    """A rendered report that passed deterministic citation checks."""

    markdown: str
    citations: tuple[VerifiedCitation, ...]
    word_count: int


class EvidenceSliceStatus(StrEnum):
    """Terminal outcomes implemented by the Milestone 3 slice."""

    COMPLETED_VERIFIED = "completed_verified"
    COMPLETED_INSUFFICIENT_EVIDENCE = "completed_insufficient_evidence"
    FAILED_EXECUTION = "failed_execution"
    FAILED_VERIFICATION = "failed_verification"


@dataclass(frozen=True, slots=True)
class EvidenceSliceResult:
    """Terminal result; an unverified report is never exposed."""

    status: EvidenceSliceStatus
    sources: tuple[SourceRecord, ...]
    evidence: tuple[AbstractEvidence, ...]
    report: VerifiedReport | None = None
    model_metadata: ModelMetadata | None = None
    failure: str | None = None

    def __post_init__(self) -> None:
        if self.status == EvidenceSliceStatus.COMPLETED_VERIFIED:
            if self.report is None or self.failure is not None:
                msg = "completed_verified requires a report and no failure"
                raise ValueError(msg)
        elif self.report is not None:
            msg = "unverified terminal results must not expose a report"
            raise ValueError(msg)
