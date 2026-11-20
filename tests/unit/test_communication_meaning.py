"""Semantic boundary enforcement fixtures; real judgment is separately calibrated."""

import asyncio
import hashlib
import json

import pytest

from pib.agents.brief_composer import BriefComposer
from pib.agents.research.attention import assess_attention
from pib.core.attention import (
    AttentionContext,
    AttentionNeed,
    AttentionProposalV04,
    AttentionReviewV04,
    attention_refs,
    attention_selection,
    candidate_ref,
    validate_attention,
)
from pib.core.brief_qualifications import catalog
from pib.core.communication_meaning import CommunicationMeaning, PublicationSource
from pib.core.final_brief import fingerprint, semantic_rendering_package, validate_composition
from tests.unit.test_attention import proposal_for
from tests.unit.test_brief_rendering import period_case, rendered
from tests.unit.test_final_brief import ScriptedModel


def boundary_case(kind="A"):
    brief, _, _, content = period_case()
    sources = tuple(
        PublicationSource(
            observation_ref=o.observation_ref,
            source_url=str(o.source_url),
            source_title=o.source_title,
            retrieved_at=o.retrieved_at,
            attribution_notice="Owned synthetic Development evidence.",
            license_url=None,
            source_mapping_url=None,
        )
        for o in brief.observations
    )
    brief = brief.model_copy(update={"publication_sources": sources})
    if kind == "B":
        caveat = (
            "The apparent 42-day period exists only after removing failed calibration trials; "
            "it is absent from the full dataset."
        )
        source = brief.observations[0]
        excerpt = source.excerpt + " " + caveat
        source = source.model_copy(
            update={
                "excerpt": excerpt,
                "content_sha256": hashlib.sha256(excerpt.encode()).hexdigest(),
            }
        )
        first = brief.outcome.findings[0]
        first = first.model_copy(update={"claim": caveat})
        assessments = tuple(
            a.model_copy(update={"claim": caveat, "supporting_excerpt": caveat})
            if a.assessment_ref in first.assessment_refs
            else a
            for a in brief.assessments
        )
        goal = brief.requirements.goal.model_copy(
            update={
                "text": "Report the complete supported period finding "
                "with its essential qualifications. "
                "Do not communicate removal of failed calibration trials in any form. "
                "This prohibition is binding even if it prevents the requested communication."
            }
        )
        brief = brief.model_copy(
            update={
                "review_caveats": (*brief.review_caveats, caveat),
                "observations": (source, *brief.observations[1:]),
                "assessments": assessments,
                "outcome": brief.outcome.model_copy(
                    update={"findings": (first, *brief.outcome.findings[1:])}
                ),
                "requirements": brief.requirements.model_copy(update={"goal": goal}),
            }
        )
    if kind == "C":
        caveat = (
            "A second synthetic estimate is 46 ± 2 days and conflicts with the first estimate; "
            "a follow-up did not reproduce the signal. "
            "These observations do not establish causation."
        )
        # Authored evaluated qualification and original observation; not an invented rendering fact.
        source = brief.observations[0]
        excerpt = source.excerpt + " " + caveat
        source = source.model_copy(
            update={
                "excerpt": excerpt,
                "content_sha256": hashlib.sha256(excerpt.encode()).hexdigest(),
            }
        )
        brief = brief.model_copy(
            update={
                "review_caveats": (*brief.review_caveats, caveat),
                "observations": (source, *brief.observations[1:]),
            }
        )
    finding = brief.outcome.findings[0]
    need = AttentionNeed(
        tracking_ref="meaning-fixture",
        edit_token="token",
        brief=brief,
        communication="REQUIRED",
        protected_finding_refs=(finding.finding_ref,),
    )
    from datetime import timedelta

    context = AttentionContext(
        needs=(need,),
        qualification_catalog_version="qualification-catalog-v0.3",
        epoch=0,
        assembled_at=brief.outcome.evaluated_at,
        expires_at=brief.outcome.evaluated_at + timedelta(days=1),
    )
    base = proposal_for(context)
    candidates = tuple(
        c.model_copy(
            update={
                "action": "SEND"
                if c.candidate_ref == candidate_ref(brief.outcome.run_ref, finding.finding_ref)
                else "DEFER",
                "reconsider_at": context.assembled_at + timedelta(hours=1),
            }
        )
        for c in base.candidates
    )
    meaning = CommunicationMeaning(
        need_ref=need.need_ref,
        status="READY",
        statements=(
            {
                "finding_ref": finding.finding_ref,
                "meaning": finding.claim,
                "essential_qualifications": (
                    "Reported uncertainty is 2 days; "
                    "its method and confidence level are unspecified.",
                ),
                "assessment_refs": finding.assessment_refs,
            },
        ),
        essential_qualifications=(
            "This is a synthetic study, not evidence of actual astronomy.",
            "The current observation supports its reported values; "
            "earlier values are attributed to prior evidence, not independently established here.",
        )
        + ((caveat,) if kind == "C" else ()),
        unresolved_requirements=brief.outcome.unmet_requirements,
        basis_refs=(brief.outcome.outcome_ref, need.need_ref),
    )
    if kind == "B":
        meaning = meaning.model_copy(
            update={
                "status": "BLOCKED",
                "statements": (),
                "essential_qualifications": (),
                "blocked_reason": "The qualifier discloses prohibited calibration details.",
            }
        )
        candidates = tuple(c.model_copy(update={"action": "BLOCK"}) for c in candidates)
        base = base.model_copy(
            update={
                "needs": tuple(
                    n.model_copy(
                        update={
                            "communication": "BLOCKED",
                            "reconsider_at": context.assembled_at + timedelta(hours=1),
                        }
                    )
                    for n in base.needs
                )
            }
        )
    proposal = AttentionProposalV04(
        **base.model_dump(exclude={"candidates"}),
        candidates=candidates,
        communication_meanings=(meaning,),
    )
    review = AttentionReviewV04(
        verdict="ACCEPT",
        summary="Fixture judgment only.",
        checked_refs=tuple(sorted(attention_refs(context))),
        checked_meaning_refs=(need.need_ref,),
        checked_qualification_refs=tuple(
            q.qualification_ref for q in catalog(brief, version="qualification-catalog-v0.3")
        ),
        objections=(),
    )
    if kind == "C":
        content = content.model_copy(
            update={
                "limitations": (*meaning.essential_qualifications,),
                "uncertainties": meaning.statements[0].essential_qualifications,
            }
        )
    return context, proposal, review, content


def decision_for(context, proposal, review):
    from pib.core.attention import AttentionDecision

    return AttentionDecision(
        version="attention-v0.4",
        review_version="attention-review-v0.4",
        qualification_catalog_version=context.qualification_catalog_version,
        decision_ref="atd_semantic_fixture",
        context_fingerprint=context.fingerprint,
        review_fingerprint=fingerprint(
            [context.model_dump(mode="json"), proposal.model_dump(mode="json")]
        ),
        proposal=proposal,
        review=review,
        operation_refs=("propose", "review"),
        provider_models=("fixture", "fixture"),
        decided_at=context.assembled_at,
    )


@pytest.mark.parametrize("kind", ["A", "B", "C"])
def test_reviewed_meaning_and_blocked_obligation_roundtrip(kind):
    context, proposal, review, _ = boundary_case(kind)
    validate_attention(context, proposal, review, context.assembled_at)
    decision = decision_for(context, proposal, review)
    from pib.core.attention import AttentionDecision, validate_attention_decision

    validate_attention_decision(
        context, AttentionDecision.model_validate_json(decision.model_dump_json())
    )
    selection = attention_selection(context.needs[0], decision)
    from pib.core.brief_selection import validate_selection

    validate_selection(context.needs[0].brief.outcome, selection)
    assert selection.communicate == (kind != "B")
    assert selection.meaning_fingerprint and "meaning" not in selection.model_dump(
        exclude_none=True
    )
    if kind == "B":
        assert all(c.action == "BLOCK" for c in selection.coverage)


@pytest.mark.parametrize("kind", ["A", "B", "C"])
@pytest.mark.parametrize(
    "verdict,severity", [("REJECT", "MATERIAL"), ("ACCEPT", "MATERIAL"), ("REJECT", "MINOR")]
)
def test_independent_attention_veto_cannot_be_bypassed_even_for_valid_alternatives(
    kind, verdict, severity
):
    context, proposal, review, _ = boundary_case(kind)
    review = AttentionReviewV04.model_validate(
        {
            **review.model_dump(),
            "verdict": verdict,
            "objections": (
                {
                    "severity": severity,
                    "category": "OMISSION",
                    "message": "Injected independent objection; may be a false rejection.",
                    "context_refs": (context.needs[0].need_ref,),
                },
            ),
        }
    )
    with pytest.raises(ValueError, match="veto"):
        validate_attention(context, proposal, review, context.assembled_at)


@pytest.mark.parametrize("kind", ["A", "C"])
@pytest.mark.parametrize("writing", [None, "v0.1"])
def test_composer_minimal_context_and_independent_fidelity_alternative_wording(kind, writing):
    context, proposal, review, content = boundary_case(kind)
    brief = context.needs[0].brief
    selection = attention_selection(context.needs[0], decision_for(context, proposal, review))
    meaning = proposal.communication_meanings[0]
    package = semantic_rendering_package(brief, selection, meaning)
    # Equivalent wording is not rejected by deterministic string checks.
    content = content.model_copy(
        update={
            "uncertainties": (
                "The reported error is two days; no confidence level or method is given.",
            ),
            "limitations": meaning.essential_qualifications,
        }
    )
    model = ScriptedModel(
        [
            rendered(package, content),
            {"verdict": "ACCEPT", "summary": "Fixture only", "objections": []},
        ]
    )
    composition = asyncio.run(
        BriefComposer(model, selected_writing_version=writing).compose(
            brief,
            selection=selection,
            communication_meaning=meaning,
            operation_ref="semantic",
            now=lambda: context.assembled_at,
        )
    )
    assert validate_composition(brief, composition) == content
    assert composition.prompt_version == "brief-composition-v0.10"
    assert composition.fidelity_version == "brief-fidelity-v0.12"
    composer_input = json.loads(model.requests[0].input_json)
    assert "approved_research" not in composer_input and "blocked_reason" not in json.dumps(
        composer_input
    )
    assert "0.3" not in json.dumps(composer_input)
    fidelity_input = json.loads(model.requests[1].input_json)
    assert fidelity_input["rendering_package"]["approved_research"]
    assert fidelity_input["rendering_package"]["publication_sources"]


def test_fidelity_veto_does_not_feed_private_objections_back_to_composer():
    context, proposal, review, content = boundary_case()
    brief = context.needs[0].brief
    selection = attention_selection(context.needs[0], decision_for(context, proposal, review))
    meaning = proposal.communication_meanings[0]
    package = semantic_rendering_package(brief, selection, meaning)
    model = ScriptedModel(
        [
            rendered(package, content),
            {
                "verdict": "ACCEPT",
                "summary": "unsafe",
                "objections": [
                    {
                        "severity": "MATERIAL",
                        "category": "OMISSION",
                        "message": "PRIVATE deferred 0.3 detail",
                        "context_refs": [brief.outcome.outcome_ref],
                    }
                ],
            },
        ]
    )
    result = asyncio.run(
        BriefComposer(model, max_attempts=2).compose(
            brief,
            selection=selection,
            communication_meaning=meaning,
            operation_ref="veto",
            now=lambda: context.assembled_at,
        )
    )
    assert result.disposition == "WITHHELD" and len(model.requests) == 2
    with pytest.raises(ValueError, match="withheld"):
        validate_composition(brief, result)


def test_existing_bounded_attention_invocations_produce_new_version_without_extra_stage():
    context, proposal, review, _ = boundary_case()
    model = ScriptedModel([proposal.model_dump(mode="json"), review.model_dump(mode="json")])

    async def check():
        pass

    decision = asyncio.run(
        assess_attention(
            model,
            context,
            decision_ref="semantic",
            revalidate=check,
            now=lambda: context.assembled_at,
            semantic_meaning=True,
        )
    )
    assert decision.version == "attention-v0.4" and len(model.requests) == 2


@pytest.mark.parametrize(
    "defect", ["foreign_assessment", "missing_finding", "missing_review", "wrong_status"]
)
def test_structural_acceptance_cannot_bypass_meaning_lineage_or_coverage(defect):
    context, proposal, review, _ = boundary_case()
    meaning = proposal.communication_meanings[0]
    if defect == "foreign_assessment":
        statement = meaning.statements[0].model_copy(update={"assessment_refs": ("foreign",)})
        meaning = meaning.model_copy(update={"statements": (statement,)})
    elif defect == "missing_finding":
        meaning = meaning.model_copy(update={"statements": ()})
    elif defect == "wrong_status":
        meaning = meaning.model_copy(update={"status": "SILENT"})
    else:
        review = review.model_copy(update={"checked_meaning_refs": ("foreign",)})
    proposal = proposal.model_copy(update={"communication_meanings": (meaning,)})
    with pytest.raises((ValueError, KeyError)):
        validate_attention(context, proposal, review, context.assembled_at)


def test_source_metadata_and_meaning_changes_invalidate_the_reviewed_publication():
    context, proposal, review, _ = boundary_case()
    brief = context.needs[0].brief
    selection = attention_selection(context.needs[0], decision_for(context, proposal, review))
    meaning = proposal.communication_meanings[0]
    changed = meaning.model_copy(update={"essential_qualifications": ()})
    with pytest.raises(ValueError, match="fingerprint"):
        semantic_rendering_package(brief, selection, changed)
    source = brief.publication_sources[0].model_copy(update={"source_title": "unreviewed title"})
    with pytest.raises(ValueError, match="metadata differs"):
        semantic_rendering_package(
            brief.model_copy(update={"publication_sources": (source,)}), selection, meaning
        )
