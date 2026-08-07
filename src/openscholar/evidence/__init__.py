"""Single-agent evidence slice and deterministic citation gate."""

from openscholar.evidence.pipeline import run_evidence_slice
from openscholar.evidence.types import (
    AbstractEvidence,
    DraftBrief,
    DraftFinding,
    EvidenceSliceRequest,
    EvidenceSliceResult,
    EvidenceSliceStatus,
    VerifiedCitation,
    VerifiedReport,
)

__all__ = [
    "AbstractEvidence",
    "DraftBrief",
    "DraftFinding",
    "EvidenceSliceRequest",
    "EvidenceSliceResult",
    "EvidenceSliceStatus",
    "VerifiedCitation",
    "VerifiedReport",
    "run_evidence_slice",
]
