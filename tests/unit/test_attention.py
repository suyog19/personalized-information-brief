"""Attention control/calibration fixtures. These do not establish model semantic quality."""

import asyncio
import json
from datetime import timedelta

import pytest

from pib.agents.research.attention import assess_attention, semantic_attention_input
from pib.core.attention import (
    AttentionContext,
    AttentionNeed,
    AttentionProposal,
    AttentionReview,
    attention_refs,
    attention_selection,
    candidate_ref,
    validate_attention,
)
from pib.core.final_brief import validate_content
from pib.model.models import ModelResponse, ModelUsage
from tests.capability_support import StaticCapabilities
from tests.unit.test_final_brief import fixture


def attention_fixture(**changes):
    brief, content = fixture()
    need = AttentionNeed(
        tracking_ref="tracking-fixture", edit_token="version-token", brief=brief, **changes
    )
    context = AttentionContext(
        needs=(need,),
        epoch=0,
        assembled_at=brief.outcome.evaluated_at,
        expires_at=brief.outcome.evaluated_at + timedelta(days=1),
    )
    return context, content


def proposal_for(context, action="SEND", communication="SEND"):
    return AttentionProposal(
        summary="Judge the complete need and its unresolved obligations together.",
        needs=tuple(
            {
                "need_ref": n.need_ref,
                "reconsider_at": context.assembled_at + timedelta(hours=1)
                if communication == "BLOCKED"
                else None,
                "communication": communication,
                "importance": "The requested measurement answers this information need.",
                "urgency": "No unsupported immediate deadline is inferred.",
                "priority": "Preserve binding communication before advisory ranking.",
                "rationale": "Evaluated evidence supports qualified communication.",
                "personalization_influence": "No personal narrative was used.",
                "basis_refs": [n.need_ref],
            }
            for n in context.needs
        ),
        candidates=tuple(
            {
                "candidate_ref": ref,
                "action": action,
                "world_novelty": "UNKNOWN",
                "knowledge_novelty": "UNKNOWN",
                "user_novelty": "UNKNOWN",
                "rationale": "Novelty remains qualified independently of publication.",
                "basis_refs": [ref],
                "reconsider_at": context.assembled_at + timedelta(hours=1)
                if action in {"DEFER", "BLOCK", "RESEARCH"}
                else None,
            }
            for ref in context.candidates
        ),
        commitments=tuple(
            {
                "commitment_ref": c.commitment_ref,
                "action": "RECONSIDER",
                "rationale": "Keep the unresolved obligation visible.",
                "reconsider_at": context.assembled_at + timedelta(hours=1),
            }
            for c in context.commitments
        ),
    )


def test_proposed_world_reference_is_citable_context_without_becoming_committed_fact():
    from tests.unit.test_world_review_remediation import record

    context, _ = attention_fixture()
    proposed = record(0).update
    need = context.needs[0]
    need = need.model_copy(
        update={"brief": need.brief.model_copy(update={"change_context": (proposed,)})}
    )
    context = context.model_copy(update={"needs": (need,)})
    proposal = proposal_for(context)
    candidate = proposal.candidates[0].model_copy(update={"basis_refs": (proposed.identity_ref,)})
    proposal = proposal.model_copy(update={"candidates": (candidate,)})
    validate_attention(context, proposal, review_for(context), context.assembled_at)
    assert not context.committed_world
    assert proposal.candidates[0].knowledge_novelty == "UNKNOWN"
    foreign = candidate.model_copy(update={"basis_refs": ("unadmitted-proposed-world",)})
    with pytest.raises(ValueError, match="foreign basis"):
        validate_attention(
            context,
            proposal.model_copy(update={"candidates": (foreign,)}),
            review_for(context),
            context.assembled_at,
        )


def review_for(context, **changes):
    return AttentionReview.model_validate(
        {
            "verdict": "ACCEPT",
            "summary": "Fixed contract fixture, not semantic judgment.",
            "checked_refs": sorted(attention_refs(context)),
            "objections": [],
            **changes,
        }
    )


class FixedAttentionModel:
    def __init__(self, context=None, proposal=None, review=None):
        self.context, self.proposal, self.review = context, proposal, review
        self.calls = []

    async def generate(self, request, output_type):
        self.calls.append(request)
        if self.context is None:
            data = json.loads(request.input_json)
            # Runtime fixtures can supply a preconstructed context through a factory.
            raise AssertionError(f"Missing fixture context for {data.keys()}")
        output = self.proposal or proposal_for(self.context)
        if output_type is AttentionReview:
            output = self.review or review_for(self.context)
        return ModelResponse(
            output=output.model_dump(mode="json"),
            provider="fixture",
            model="fixed-unpaid",
            usage=ModelUsage(),
        )


def test_holistic_two_calls_and_input_identity_minimization():
    context, _ = attention_fixture()
    model = FixedAttentionModel(context)
    checks = []

    async def check():
        checks.append(True)

    decision = asyncio.run(
        assess_attention(
            model,
            context,
            decision_ref="atd_fixture",
            revalidate=check,
            now=lambda: context.assembled_at,
        )
    )
    assert len(model.calls) == 2 and len(checks) == 3
    assert model.calls[0].prompt_version == "attention-proposal-v0.3"
    assert model.calls[1].prompt_version == "attention-review-v0.3"
    assert "tracking-fixture" not in model.calls[0].input_json
    assert "version-token" not in model.calls[0].input_json
    assert "epoch" not in json.loads(model.calls[0].input_json)
    assert attention_selection(context.needs[0], decision).selected_refs == {"finding:1"}


@pytest.mark.parametrize("action", ["DEFER", "SUPPRESS", "RESEARCH", "BLOCK"])
def test_protected_findings_cannot_be_filtered_even_with_accept(action):
    context, _ = attention_fixture()
    with pytest.raises(ValueError):
        validate_attention(
            context, proposal_for(context, action), review_for(context), context.assembled_at
        )


@pytest.mark.parametrize("communication", ["SILENT", "BLOCKED"])
def test_every_occurrence_obligation_survives_low_relevance(communication):
    context, _ = attention_fixture(communication="REQUIRED")
    with pytest.raises(ValueError, match="required occurrence"):
        validate_attention(
            context,
            proposal_for(context, communication=communication),
            review_for(context),
            context.assembled_at,
        )


@pytest.mark.parametrize("action", ["DEFER", "SUPPRESS", "RESEARCH"])
def test_valid_optional_alternatives_are_representable(action):
    context, _ = attention_fixture(communication="OPTIONAL", protected_finding_refs=())
    validate_attention(
        context, proposal_for(context, action, "SILENT"), review_for(context), context.assembled_at
    )


def test_permission_cannot_be_granted_by_model_or_obligation():
    context, _ = attention_fixture(permitted=False, communication="REQUIRED")
    with pytest.raises(ValueError, match="permission"):
        validate_attention(
            context, proposal_for(context), review_for(context), context.assembled_at
        )
    validate_attention(
        context,
        proposal_for(context, "BLOCK", "BLOCKED"),
        review_for(context),
        context.assembled_at,
    )


@pytest.mark.parametrize(
    "category",
    [
        "OBLIGATION",
        "OMISSION",
        "NOVELTY",
        "URGENCY",
        "CONSOLIDATION",
        "PRIVACY",
        "DEFERRAL",
        "CONTEXT",
    ],
)
@pytest.mark.parametrize("verdict", ["ACCEPT", "REJECT"])
def test_calibration_defect_objections_veto_even_false_accept(category, verdict):
    context, _ = attention_fixture()
    review = review_for(
        context,
        verdict=verdict,
        objections=[
            {
                "severity": "MATERIAL",
                "category": category,
                "message": "Injected material defect.",
                "context_refs": [next(iter(context.candidates))],
            }
        ],
    )
    with pytest.raises(ValueError, match="veto"):
        validate_attention(context, proposal_for(context), review, context.assembled_at)


@pytest.mark.parametrize("refs", [[], ["foreign"], ["foreign", "foreign"]])
def test_missing_foreign_or_duplicate_evaluator_coverage_rejected(refs):
    context, _ = attention_fixture()
    with pytest.raises(ValueError, match="coverage"):
        validate_attention(
            context,
            proposal_for(context),
            review_for(context, checked_refs=refs),
            context.assembled_at,
        )


def test_incomplete_context_cannot_authorize_silence():
    context, _ = attention_fixture(communication="OPTIONAL", protected_finding_refs=())
    context = context.model_copy(update={"complete": False})
    with pytest.raises(ValueError, match="incomplete"):
        validate_attention(
            context,
            proposal_for(context, "SUPPRESS", "SILENT"),
            review_for(context),
            context.assembled_at,
        )


@pytest.mark.parametrize("novelty", ["NEW", "KNOWN", "CHANGED"])
def test_unknown_exposure_is_neither_seen_nor_unseen(novelty):
    context, _ = attention_fixture()
    proposal = proposal_for(context)
    changed = proposal.model_copy(
        update={
            "candidates": (proposal.candidates[0].model_copy(update={"user_novelty": novelty}),)
        }
    )
    with pytest.raises(ValueError, match="exposure"):
        validate_attention(context, changed, review_for(context), context.assembled_at)


def test_missing_candidate_cannot_be_hidden_from_review():
    context, _ = attention_fixture()
    proposal = proposal_for(context).model_copy(update={"candidates": ()})
    with pytest.raises(ValueError, match="candidate coverage"):
        validate_attention(context, proposal, review_for(context), context.assembled_at)


def test_attention_does_not_change_legacy_all_findings_validator():
    context, content = attention_fixture()
    validate_content(context.needs[0].brief, content)
    with pytest.raises(ValueError, match="omits"):
        validate_content(context.needs[0].brief, content.model_copy(update={"findings": ()}))


def test_source_text_and_personal_context_have_distinct_authority():
    context, _ = attention_fixture()
    payload = semantic_attention_input(context)
    assert "candidate_index" in payload
    assert context.needs[0].advisory is None
    assert candidate_ref("one-run", "finding:1") != candidate_ref("other-run", "finding:1")


@pytest.mark.parametrize("action", ["SUPPRESS", "DEFER", "RESEARCH"])
def test_reviewed_canonical_policy_interpretation_can_authorize_legitimate_silence(action):
    context, _ = attention_fixture()
    proposal = proposal_for(context, action, "SILENT")
    judgment = proposal.needs[0].model_copy(
        update={
            "policy_status": "ASSESSED",
            "communication_obligation": "OPTIONAL",
            "policy_basis_refs": (context.needs[0].brief.intent.canonical_ref,),
        }
    )
    proposal = proposal.model_copy(update={"needs": (judgment,)})
    validate_attention(context, proposal, review_for(context), context.assembled_at)


def test_semantic_policy_cannot_relax_previously_accepted_required_control():
    context, _ = attention_fixture(communication="REQUIRED")
    proposal = proposal_for(context, "SUPPRESS", "SILENT")
    judgment = proposal.needs[0].model_copy(
        update={
            "policy_status": "ASSESSED",
            "communication_obligation": "OPTIONAL",
            "policy_basis_refs": (context.needs[0].brief.intent.canonical_ref,),
        }
    )
    with pytest.raises(ValueError, match="required occurrence"):
        validate_attention(
            context,
            proposal.model_copy(update={"needs": (judgment,)}),
            review_for(context),
            context.assembled_at,
        )


@pytest.mark.parametrize("known", [False, True])
def test_correction_target_must_be_an_authoritative_exposure(known):
    from pib.core.attention import Exposure

    context, _ = attention_fixture()
    exposure = Exposure(
        brief_ref="previous-publication",
        run_ref="previous-run",
        finding_refs=("prior-finding",),
        published_at=context.assembled_at,
    )
    if known:
        context = context.model_copy(update={"exposures": (exposure,)})
    proposal = proposal_for(context)
    proposal = proposal.model_copy(
        update={
            "candidates": (
                proposal.candidates[0].model_copy(update={"correction_of": exposure.brief_ref}),
            )
        }
    )
    if known:
        validate_attention(context, proposal, review_for(context), context.assembled_at)
    else:
        with pytest.raises(ValueError, match="unexposed publication"):
            validate_attention(context, proposal, review_for(context), context.assembled_at)


@pytest.mark.parametrize("authorized", [False, True])
def test_explicit_authorized_user_knowledge_is_distinct_from_unknown_exposure(authorized):
    context, _ = attention_fixture()
    need = context.needs[0].model_copy(
        update={
            "advisory": {
                "authority": "ADVISORY_ONLY",
                "outcome": "AVAILABLE",
                "generation": 1,
                "narratives": [
                    {"id": "knowledge:1", "prose": "The user explicitly knows this result."}
                ],
            }
        }
    )
    context = context.model_copy(update={"needs": (need,)})
    proposal = proposal_for(context)
    candidate = proposal.candidates[0].model_copy(
        update={
            "user_novelty": "KNOWN",
            "user_knowledge_refs": ("knowledge:1" if authorized else "foreign-knowledge",),
        }
    )
    proposal = proposal.model_copy(update={"candidates": (candidate,)})
    if authorized:
        validate_attention(context, proposal, review_for(context), context.assembled_at)
        assert candidate.world_novelty == candidate.knowledge_novelty == "UNKNOWN"
    else:
        with pytest.raises(ValueError, match="unauthorized knowledge"):
            validate_attention(context, proposal, review_for(context), context.assembled_at)


@pytest.mark.parametrize("replacement,at_expiry", [(False, False), (False, True), (True, False)])
def test_reconsideration_cannot_outlive_original_support_without_new_evidence(
    replacement, at_expiry
):
    from pib.core.attention import AttentionCommitment

    context, _ = attention_fixture()
    need = context.needs[0]
    old = AttentionCommitment(
        commitment_ref="outstanding",
        tracking_ref=need.tracking_ref,
        canonical_ref=need.brief.intent.canonical_ref,
        canonical_version=need.brief.intent.canonical_version,
        edit_token=need.edit_token,
        candidate_ref="prior-candidate",
        decision_ref="prior-decision",
        version=1,
        state="OPEN",
        reconsider_at=context.assembled_at,
        expires_at=context.assembled_at + timedelta(minutes=30),
    )
    context = context.model_copy(update={"commitments": (old,)})
    proposal = proposal_for(context)
    resolution = proposal.commitments[0].model_copy(
        update={
            "replacement_candidate_ref": next(iter(context.candidates)) if replacement else None,
            "reconsider_at": old.expires_at
            if at_expiry
            else context.assembled_at + timedelta(hours=1),
        }
    )
    proposal = proposal.model_copy(update={"commitments": (resolution,)})
    if replacement or at_expiry:
        validate_attention(context, proposal, review_for(context), context.assembled_at)
    else:
        with pytest.raises(ValueError, match="supporting retention"):
            validate_attention(context, proposal, review_for(context), context.assembled_at)


@pytest.mark.parametrize("world_access", ["allowed", "denied", "unavailable"])
def test_private_replay_revalidates_world_source_authority_without_new_model_calls(world_access):
    from types import SimpleNamespace
    from unittest.mock import AsyncMock

    from pib.application.attention import AttentionIntelligence
    from pib.application.world import WorldKnowledge
    from pib.core.attention import AttentionDecision, fingerprint
    from pib.core.errors import PortError
    from pib.identity.models import Principal
    from tests.unit.test_world_review_remediation import Access, Candidates, Rights, record

    context, _ = attention_fixture()
    proposal = proposal_for(context)
    decision = AttentionDecision(
        decision_ref="atd_replay",
        context_fingerprint=context.fingerprint,
        review_fingerprint=fingerprint(
            [context.model_dump(mode="json"), proposal.model_dump(mode="json")]
        ),
        proposal=proposal,
        review=review_for(context),
        operation_refs=("propose", "review"),
        provider_models=("fixture/unpaid", "fixture/unpaid"),
        decided_at=context.assembled_at,
    )
    revision = record(0)
    world = WorldKnowledge(
        Candidates((revision,)),
        Access(denied=("run:0",) if world_access == "denied" else ()),
        Rights(),
        capabilities=StaticCapabilities(enable_world_knowledge=True),
    )
    repository = SimpleNamespace(replay=AsyncMock(return_value=decision), revalidate=AsyncMock())
    service = AttentionIntelligence(
        repository,
        Access(),
        Rights(),
        world=world if world_access != "unavailable" else None,
        capabilities=StaticCapabilities(
            enable_world_knowledge=True,
            enable_attention_intelligence=True,
            enable_personalized_research=True,
            enable_feedback_adaptation=True,
        ),
    )
    model = FixedAttentionModel(context)
    operation = service.evaluate(
        Principal(user_id="synthetic"),
        context.needs,
        model=model,
        operation_key="retry",
        runtime_run_ref="runtime",
        expires_at=context.expires_at,
        committed_world=(revision,),
    )
    if world_access == "allowed":
        assert asyncio.run(operation) == decision
    else:
        with pytest.raises((ValueError, PortError)):
            asyncio.run(operation)
    assert not model.calls


@pytest.mark.parametrize("source", ["exposure", "feedback"])
@pytest.mark.parametrize("known", [False, True])
def test_decision_may_cite_actual_communication_or_scoped_feedback_but_not_foreign_refs(
    source, known
):
    from pib.core.attention import AttentionFeedback, Exposure

    context, _ = attention_fixture()
    exposure = Exposure(
        brief_ref="communicated",
        run_ref="prior-run",
        finding_refs=(),
        published_at=context.assembled_at,
    )
    feedback = AttentionFeedback(
        feedback_ref="reaction",
        brief_ref=exposure.brief_ref,
        kind="RELEVANCE",
        expression="Reconsider this need.",
        recorded_at=context.assembled_at,
    )
    context = context.model_copy(update={"exposures": (exposure,), "feedback": (feedback,)})
    ref = exposure.brief_ref if source == "exposure" else feedback.feedback_ref
    ref = ref if known else "foreign-reference"
    proposal = proposal_for(context)
    proposal = proposal.model_copy(
        update={
            "needs": (proposal.needs[0].model_copy(update={"basis_refs": (ref,)}),),
            "candidates": (proposal.candidates[0].model_copy(update={"basis_refs": (ref,)}),),
        }
    )
    review = review_for(
        context,
        objections=[
            {
                "severity": "MINOR",
                "category": "RELEVANCE",
                "message": "Qualified influence.",
                "context_refs": [ref],
            }
        ],
    )
    if known:
        validate_attention(context, proposal, review, context.assembled_at)
    else:
        with pytest.raises(ValueError, match="foreign citations"):
            validate_attention(context, proposal, review, context.assembled_at)


@pytest.mark.parametrize("known", [False, True])
def test_independent_privacy_review_can_cite_only_authorized_personal_context(known):
    context, _ = attention_fixture()
    need = context.needs[0].model_copy(
        update={
            "advisory": {
                "authority": "ADVISORY_ONLY",
                "narratives": [{"id": "memory", "prose": "Advisory only."}],
            }
        }
    )
    context = context.model_copy(update={"needs": (need,)})
    review = review_for(
        context,
        objections=[
            {
                "severity": "MATERIAL",
                "category": "PRIVACY",
                "message": "Injected personal misuse.",
                "context_refs": ["memory" if known else "foreign-memory"],
            }
        ],
    )
    with pytest.raises(
        ValueError, match="independent review veto" if known else "foreign citations"
    ):
        validate_attention(context, proposal_for(context), review, context.assembled_at)


@pytest.mark.parametrize("kind", ["finding", "assessment", "outcome", "review", "requirement"])
@pytest.mark.parametrize("known", [False, True])
def test_basis_citation_closure_includes_all_admitted_evidence_and_provenance(kind, known):
    context, _ = attention_fixture()
    brief = context.needs[0].brief
    refs = {
        "finding": brief.outcome.findings[0].finding_ref,
        "assessment": brief.assessments[0].assessment_ref,
        "outcome": brief.outcome.outcome_ref,
        "review": brief.research_review_ref,
        "requirement": brief.requirements.goal.evidence_refs[0],
    }
    ref = refs[kind] if known else "foreign-evidence"
    proposal = proposal_for(context)
    proposal = proposal.model_copy(
        update={
            "needs": (proposal.needs[0].model_copy(update={"basis_refs": (ref,)}),),
            "candidates": (proposal.candidates[0].model_copy(update={"basis_refs": (ref,)}),),
        }
    )
    if known:
        validate_attention(context, proposal, review_for(context), context.assembled_at)
    else:
        with pytest.raises(ValueError, match="foreign basis"):
            validate_attention(context, proposal, review_for(context), context.assembled_at)
