"""Deterministic citation resolution and report publication gate."""

from openscholar.evidence.types import (
    AbstractEvidence,
    DraftBrief,
    VerifiedCitation,
    VerifiedReport,
)
from openscholar.sources.types import SourceRecord


class CitationVerificationError(Exception):
    """A draft attempted to publish an invalid or over-limit report."""


def _word_count(value: str) -> int:
    return len(value.split())


def verify_and_render_brief(
    draft: DraftBrief,
    evidence: tuple[AbstractEvidence, ...],
    sources: tuple[SourceRecord, ...],
    *,
    max_words: int,
) -> VerifiedReport:
    """Resolve allow-listed IDs, render metadata, and enforce the word limit."""

    evidence_by_id = {item.evidence_id: item for item in evidence}
    source_by_id = {source.source_id: source for source in sources}
    ordered_ids: list[str] = []

    for finding in draft.findings:
        for evidence_id in finding.evidence_ids:
            if evidence_id not in evidence_by_id:
                msg = f"draft cited unknown evidence ID {evidence_id!r}"
                raise CitationVerificationError(msg)
            if evidence_id not in ordered_ids:
                ordered_ids.append(evidence_id)

    citations: list[VerifiedCitation] = []
    citation_numbers = {
        evidence_id: number for number, evidence_id in enumerate(ordered_ids, start=1)
    }
    for evidence_id in ordered_ids:
        passage = evidence_by_id[evidence_id]
        if passage.source_id not in source_by_id:
            msg = f"evidence {evidence_id!r} referenced an unknown source"
            raise CitationVerificationError(msg)
        citations.append(
            VerifiedCitation(
                number=citation_numbers[evidence_id],
                evidence_id=evidence_id,
                source_id=passage.source_id,
                excerpt=passage.text,
            )
        )

    lines = [f"# {draft.title}", "", "## Findings", ""]
    for finding in draft.findings:
        markers = " ".join(
            f"[{citation_numbers[evidence_id]}]" for evidence_id in finding.evidence_ids
        )
        lines.append(f"- {finding.statement} {markers}")

    lines.extend(["", "## Evidence limitations", ""])
    lines.extend(f"- {limitation}" for limitation in draft.limitations)
    lines.extend(["", "## Sources", ""])
    for citation in citations:
        source = source_by_id[citation.source_id]
        author_text = ", ".join(source.authors) if source.authors else "Unknown authors"
        lines.append(
            f"{citation.number}. {author_text}. *{source.title}*. "
            f"{source.canonical_url} (evidence tier: abstract)"
        )

    markdown = "\n".join(lines)
    word_count = _word_count(markdown)
    if word_count > max_words:
        msg = f"draft contained {word_count} words; maximum is {max_words}"
        raise CitationVerificationError(msg)

    return VerifiedReport(
        markdown=markdown,
        citations=tuple(citations),
        word_count=word_count,
    )
