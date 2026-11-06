"""Synthetic evidence isolation tests; these do not exercise a live model."""

import pytest

from pib.core.research import BriefingFinding, EvidenceAssessment, Finding
from pib.core.research_isolation import ISOLATION_LIMITATION, isolate_invalid_evidence
from pib.core.research_review import validate_research_proposal
from tests.unit.test_research_review import proposal_fixture


def mixed_proposal():
    intent, proposal, (first,) = proposal_fixture()
    second = first.model_copy(
        update={
            "observation_ref": "source:2",
            "source_url": "https://other.example/report",
            "excerpt": "An independent sample also measured 42.",
        }
    )
    valid = proposal.assessments[0]
    invalid = valid.model_copy(
        update={
            "assessment_ref": "assessment:bad",
            "observation_ref": "source:2",
            "supporting_excerpt": "An independent sample measured 43.",
        }
    )
    contrary = EvidenceAssessment(
        assessment_ref="assessment:counter",
        observation_ref="source:2",
        claim=valid.claim,
        support="DISPUTED",
        supporting_excerpt="measured 42",
        limitations=("Sample differs",),
    )
    finding = proposal.outcome.findings[0].model_copy(
        update={
            "assessment_refs": (
                valid.assessment_ref,
                invalid.assessment_ref,
                contrary.assessment_ref,
            )
        }
    )
    second_finding = Finding(
        finding_ref="finding:lost",
        claim=valid.claim,
        assessment_refs=(invalid.assessment_ref,),
        uncertainty="The omitted estimate is uncertain.",
    )
    briefing_finding = BriefingFinding(
        finding_ref=second_finding.finding_ref,
        text=second_finding.claim,
        citation_observation_refs=(second.observation_ref,),
    )
    outcome = proposal.outcome.model_copy(
        update={"findings": (finding, second_finding), "limitations": ("Existing limitation",)}
    )
    briefing = proposal.briefing.model_copy(
        update={
            "findings": (*proposal.briefing.findings, briefing_finding),
            "limitations": ("Existing limitation", second_finding.uncertainty),
            "summary": "Original untrusted summary.",
        }
    )
    proposal = proposal.model_copy(
        update={"outcome": outcome, "briefing": briefing, "assessments": (valid, invalid, contrary)}
    )
    return intent, proposal, (first, second)


def test_isolates_only_bad_support_preserves_counterevidence_and_original():
    intent, proposal, observations = mixed_proposal()
    before = proposal.model_dump_json()
    result = isolate_invalid_evidence(intent, proposal, observations)
    assert proposal.model_dump_json() == before == result.original_proposal.model_dump_json()
    assert result.excluded_assessment_refs == ("assessment:bad",)
    assert result.excluded_finding_refs == ("finding:lost",)
    assert result.proposal.outcome.assessment == "PARTIAL"
    assert result.proposal.outcome.findings[0].assessment_refs == (
        "assessment:1",
        "assessment:counter",
    )
    assert result.proposal.assessments[-1] == proposal.assessments[-1]
    assert "The omitted estimate is uncertain." in result.proposal.outcome.limitations
    assert ISOLATION_LIMITATION in result.proposal.briefing.limitations
    assert "Original untrusted summary" not in result.proposal.briefing.summary
    validate_research_proposal(intent, result.proposal, observations)


def test_fully_invalid_support_fails_closed():
    intent, proposal, observations = mixed_proposal()
    bad = proposal.assessments[1]
    proposal = proposal.model_copy(
        update={
            "assessments": (bad,),
            "outcome": proposal.outcome.model_copy(
                update={"findings": (proposal.outcome.findings[1],)}
            ),
            "briefing": proposal.briefing.model_copy(
                update={"findings": (proposal.briefing.findings[1],)}
            ),
        }
    )
    with pytest.raises(ValueError, match="no independently supported finding"):
        isolate_invalid_evidence(intent, proposal, observations)


def test_one_bad_assessment_shared_by_multiple_findings_is_removed_from_each():
    intent, proposal, observations = mixed_proposal()
    original = proposal.outcome.findings[0]
    another = original.model_copy(update={"finding_ref": "finding:another"})
    another_display = BriefingFinding(
        finding_ref=another.finding_ref,
        text=another.claim,
        citation_observation_refs=("source:1", "source:2"),
    )
    proposal = proposal.model_copy(
        update={
            "outcome": proposal.outcome.model_copy(
                update={"findings": (*proposal.outcome.findings, another)}
            ),
            "briefing": proposal.briefing.model_copy(
                update={"findings": (*proposal.briefing.findings, another_display)}
            ),
        }
    )
    result = isolate_invalid_evidence(intent, proposal, observations)
    assert all("assessment:bad" not in f.assessment_refs for f in result.proposal.outcome.findings)
    assert len(result.proposal.outcome.findings) == 2
    assert all(
        f.citation_observation_refs == ("source:1",) for f in result.proposal.briefing.findings
    )


@pytest.mark.parametrize("support", ["DISPUTED", "INSUFFICIENT"])
def test_invalid_counterevidence_fails_closed(support):
    intent, proposal, observations = mixed_proposal()
    counter = proposal.assessments[-1].model_copy(
        update={"support": support, "supporting_excerpt": "invented contrary text"}
    )
    proposal = proposal.model_copy(update={"assessments": (*proposal.assessments[:-1], counter)})
    with pytest.raises(ValueError, match="cannot safely exclude"):
        isolate_invalid_evidence(intent, proposal, observations)


@pytest.mark.parametrize(
    "change",
    [
        {"limitations": ("Important caveat",)},
        {"competing_observation_refs": ("source:1",)},
        {"observation_ref": "source:foreign"},
    ],
)
def test_unsafe_evidence_fails_closed(change):
    intent, proposal, observations = mixed_proposal()
    bad = proposal.assessments[1].model_copy(update=change)
    proposal = proposal.model_copy(
        update={"assessments": (proposal.assessments[0], bad, proposal.assessments[2])}
    )
    with pytest.raises(ValueError):
        isolate_invalid_evidence(intent, proposal, observations)


def test_duplicate_observation_fails_closed():
    intent, proposal, observations = mixed_proposal()
    with pytest.raises(ValueError, match="duplicate source"):
        isolate_invalid_evidence(intent, proposal, (*observations, observations[0]))


def test_foreign_citation_and_claim_mismatch_fail_closed():
    intent, proposal, observations = mixed_proposal()
    displayed = proposal.briefing.findings[0].model_copy(
        update={"citation_observation_refs": ("source:foreign",)}
    )
    altered = proposal.model_copy(
        update={
            "briefing": proposal.briefing.model_copy(
                update={"findings": (displayed, proposal.briefing.findings[1])}
            )
        }
    )
    with pytest.raises(ValueError):
        isolate_invalid_evidence(intent, altered, observations)
    altered = proposal.model_copy(
        update={
            "outcome": proposal.outcome.model_copy(
                update={
                    "findings": (
                        proposal.outcome.findings[0].model_copy(
                            update={"claim": "A different claim"}
                        ),
                        proposal.outcome.findings[1],
                    )
                }
            )
        }
    )
    with pytest.raises(ValueError):
        isolate_invalid_evidence(intent, altered, observations)


def test_limitation_capacity_fails_closed():
    intent, proposal, observations = mixed_proposal()
    limits = tuple(f"Existing limit {n}" for n in range(20))
    altered = proposal.model_copy(
        update={
            "outcome": proposal.outcome.model_copy(update={"limitations": limits}),
            "briefing": proposal.briefing.model_copy(update={"limitations": limits}),
        }
    )
    with pytest.raises(ValueError):
        isolate_invalid_evidence(intent, altered, observations)
