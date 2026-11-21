"""Source-passage release v0.1; retention never implies redistribution.

This deterministic retained-text overlap veto supplements independent semantic
review. It does not decide source licensing or prove arbitrary paraphrase quality.
"""

import re
import unicodedata
from collections.abc import Iterable
from typing import Any

from pib.core.final_brief import FinalBriefContent
from pib.core.research import EvidenceAssessment, ResearchPublication, SourceObservation
from pib.memory.research_privacy import mask_research_opaque_identities
from pib.persistence.research_execution import SourcePermit

SOURCE_PASSAGE_RELEASE_VERSION = "source-passage-release-v0.1"
WITHHELD_PASSAGE = "[Source passage withheld]"
RELAXED_SOURCE_PASSAGE_RELEASE = "relaxed-local-demo-v0.1"
_relaxed_release = False


def configure_relaxed_release(enabled: bool) -> None:
    """Process-wide opt-in set only by the localhost Academic Demo composition root."""
    global _relaxed_release
    _relaxed_release = enabled


def source_passage_release_relaxed() -> bool:
    return _relaxed_release


def rights_feedback(content: FinalBriefContent, passages: tuple[str, ...]) -> str | None:
    """Same release validator as storage; no source text or deferred context in feedback."""
    if not contains_source_passage(brief_narrative(content), passages):
        return None
    fields = [
        name
        for name, value in content.model_dump(mode="json").items()
        if name != "findings" and contains_source_passage(value, passages)
    ]
    fields += [
        "finding:" + f.finding_ref
        for f in content.findings
        if contains_source_passage(f.text, passages)
    ]
    return (
        "source-passage-release-v0.1: prohibited source wording in "
        + ", ".join(fields or ["adjacent communication fields"])
        + ". Independently express the same permitted facts; retain citations and all "
        "qualifications. No additional source text or rights are authorized."
    )


def rights_feedback_privacy_text(
    content: FinalBriefContent, passages: tuple[str, ...], reason: str
) -> str:
    """Bind generated feedback to actual fields/rights before projecting its IDs.

    Keep arbitrary reasons and appended text strict. This changes only a scan
    projection; original feedback, requests, receipts and stored history stay exact.
    """
    expected = rights_feedback(content, passages)
    if expected is None or not reason.startswith(expected):
        return reason
    projected = expected
    for finding in content.findings:
        opaque = mask_research_opaque_identities({"finding_ref": finding.finding_ref})
        projected = projected.replace(
            "finding:" + finding.finding_ref, "finding:" + opaque["finding_ref"]
        )
    return projected + reason[len(expected) :]


def brief_narrative(content: FinalBriefContent) -> tuple[str, ...]:
    """Visible prose from the typed brief; hidden references cannot split a quote."""
    return (
        content.title,
        content.summary.text,
        *(f.text for f in content.findings),
        *(b.text for b in content.explanation),
        *content.uncertainties,
        *content.limitations,
        *content.unresolved_requirements,
    )


def research_narrative(proposal: ResearchPublication) -> tuple[str, ...]:
    briefing, outcome = proposal.briefing, proposal.outcome
    texts = [
        briefing.title,
        briefing.summary,
        *(f.text for f in briefing.findings),
        *briefing.limitations,
        *(f.claim for f in outcome.findings),
        *(f.uncertainty for f in outcome.findings if f.uncertainty),
        *outcome.limitations,
        *outcome.unmet_requirements,
    ]
    for update in proposal.world_knowledge.updates if proposal.world_knowledge else ():
        texts.extend(
            (
                update.title,
                update.understanding,
                update.uncertainty,
                update.applicability,
                update.reason,
                update.previous_understanding or "",
                update.temporal.qualification,
                *update.aliases,
                *(link.rationale for link in update.links),
            )
        )
    return tuple(texts)


def _words(text: str) -> tuple[str, ...]:
    return tuple(re.findall(r"[^\W_]+", unicodedata.normalize("NFKC", text).casefold()))


def restricted_passages(
    observations: Iterable[SourceObservation],
    permits: Iterable[SourcePermit],
    assessments: Iterable[EvidenceAssessment] = (),
) -> tuple[str, ...]:
    if _relaxed_release:
        # Explicit localhost Academic Demo opt-in: no passage is treated as restricted,
        # so composition, storage validation and display projection stay consistent.
        return ()
    by_ref = {p.observation_ref: p for p in permits}
    originals = tuple(observations)
    restricted = {
        o.observation_ref
        for o in originals
        if (o.observation_ref not in by_ref or not by_ref[o.observation_ref].display_excerpt)
    }
    return tuple(
        o.excerpt for o in originals if o.observation_ref in restricted and o.excerpt
    ) + tuple(
        a.supporting_excerpt
        for a in assessments
        if a.observation_ref in restricted and a.supporting_excerpt
    )


def _strings(value: Any) -> Iterable[str]:
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from _strings(item)
    elif isinstance(value, (tuple, list)):
        for item in value:
            yield from _strings(item)


def contains_source_passage(value: Any, passages: Iterable[str]) -> bool:
    # Join leaves to catch a passage split across adjacent rendered fields.
    output = _words(" ".join(_strings(value)))
    if not output:
        return False
    for passage in passages:
        source = _words(passage)
        # Eight consecutive words, or the entire shorter (3+ word) source.
        # Case, Unicode compatibility, punctuation and whitespace do not evade it.
        width = min(8, len(source))
        if width < 3:
            continue
        spans = {source[i : i + width] for i in range(len(source) - width + 1)}
        if any(output[i : i + width] in spans for i in range(len(output) - width + 1)):
            return True
    return False


def passage_safe_projection(
    value: Any, passages: tuple[str, ...], *, narrative: tuple[str, ...] = ()
) -> Any:
    """Redact contributing leaves, including passages split across fields.

    No key name grants authority. Owners may reinsert exact bound citation
    metadata after screening narrative. Internal records are never modified.
    """
    if not passages:
        return value
    screened = passage_safe_projection(narrative, passages) if narrative else ()
    blocked_values = {
        original
        for original, released in zip(narrative, screened, strict=True)
        if released == WITHHELD_PASSAGE
    }
    leaves = tuple(_strings(value))
    tokens: list[str] = []
    owners: list[int] = []
    for index, leaf in enumerate(leaves):
        words = _words(leaf)
        tokens.extend(words)
        owners.extend([index] * len(words))
    blocked: set[int] = set()
    for passage in passages:
        source = _words(passage)
        width = min(8, len(source))
        if width < 3:
            continue
        spans = {source[i : i + width] for i in range(len(source) - width + 1)}
        for index in range(len(tokens) - width + 1):
            if tuple(tokens[index : index + width]) in spans:
                blocked.update(owners[index : index + width])
    position = iter(range(len(leaves)))

    def project(item: Any) -> Any:
        if isinstance(item, str):
            return WITHHELD_PASSAGE if next(position) in blocked or item in blocked_values else item
        if isinstance(item, dict):
            return {
                WITHHELD_PASSAGE if contains_source_passage(str(key), passages) else key: project(
                    child
                )
                for key, child in item.items()
            }
        if isinstance(item, (tuple, list)):
            return [project(child) for child in item]
        return item

    return project(value)
