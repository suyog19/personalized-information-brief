"""Bounded repair fixtures prove routing, never real-model semantic quality."""

import asyncio
import json

import pytest

from pib.agents.research.attention import assess_attention
from pib.core.attention import AttentionReview
from pib.core.errors import ErrorCategory, PortError
from pib.runtime.policy import fail
from tests.unit.test_attention import (
    FixedAttentionModel,
    attention_fixture,
    proposal_for,
    review_for,
)


@pytest.mark.parametrize(
    "mode,calls,reason",
    [
        ("accept", 4, "FRESH_REVIEW_ACCEPTED"),
        ("reject", 4, "CORRECTED_REVISION_REJECTED"),
        ("resource", 2, "ATTENTION_CORRECTION_MODEL_CALL_HEADROOM"),
        ("privacy", 2, "NON_REPAIRABLE_REVIEW"),
        ("critical", 2, "NON_REPAIRABLE_REVIEW"),
        ("foreign", 2, None),
        ("disabled", 2, "DISABLED"),
        ("empty", 2, "NON_REPAIRABLE_REVIEW"),
    ],
)
def test_one_correction_with_fresh_review_and_binding_veto(mode, calls, reason):
    context, _ = attention_fixture()
    original = proposal_for(context)
    objection = {
        "severity": "CRITICAL" if mode == "critical" else "MATERIAL",
        "category": "PRIVACY" if mode == "privacy" else "OMISSION",
        "message": "The qualification applies to the comparison as well as the first finding.",
        "context_refs": ["foreign" if mode == "foreign" else context.needs[0].need_ref],
    }
    rejection = review_for(
        context, verdict="REJECT", objections=[] if mode == "empty" else [objection]
    )

    class Model(FixedAttentionModel):
        async def generate(self, request, output_type):
            self.review = rejection
            if output_type is AttentionReview and len(self.calls) == 3 and mode != "reject":
                self.review = review_for(context)
            return await super().generate(request, output_type)

    model = Model(context, original)
    events = []
    checks = []

    async def revalidate():
        checks.append(True)

    async def admission():
        if mode == "resource":
            raise fail(
                ErrorCategory.RESOURCE_LIMIT_REACHED,
                "ATTENTION_CORRECTION_MODEL_CALL_HEADROOM",
            )

    async def event(status, data):
        events.append((status, data))

    async def execute():
        return await assess_attention(
            model,
            context,
            decision_ref="atd_correction",
            revalidate=revalidate,
            now=lambda: context.assembled_at,
            correction=mode != "disabled",
            commitment_authority=mode == "accept",
            correction_admission=admission,
            correction_event=event,
        )

    if mode == "accept":
        decision = asyncio.run(execute())
        assert decision.review.verdict == "ACCEPT"
        assert decision.operation_refs == (
            "atd_correction:correct",
            "atd_correction:correct-review",
        )
        correction = json.loads(model.calls[2].input_json)
        assert correction["independent_review"] == rejection.model_dump(mode="json")
        assert correction["prior_proposal"] == original.model_dump(mode="json")
        rereview = json.loads(model.calls[3].input_json)
        assert rereview["full_context"] == correction["full_context"]
        assert "independent_review" not in rereview
        assert (
            model.calls[0].output_schema_version
            == model.calls[2].output_schema_version
            == ("attention-v0.1-commitment-authority-v0.1")
        )
        assert (
            model.calls[1].prompt_version
            == model.calls[3].prompt_version
            == ("attention-review-v0.3-commitment-authority-v0.1")
        )
        assert len(checks) == 6
    else:
        with pytest.raises((ValueError, PortError)):
            asyncio.run(execute())
    assert len(model.calls) == calls
    assert len({r.operation_ref for r in model.calls}) == calls
    assert (events[-1][1]["reason"] if events else None) == reason


@pytest.mark.parametrize("accepted", [True, False])
def test_six_qualified_findings_share_two_performance_caveats_after_review(accepted):
    """Constructed from the owner's incident description, not an exact retained replay."""
    import hashlib

    from pib.core.attention import AttentionProposalV02, AttentionReviewV02, attention_refs
    from pib.core.brief_qualifications import catalog

    context, _ = attention_fixture()
    brief = context.needs[0].brief
    claims = (
        "Synthetic latency is 12 ms.",
        "The synthetic architecture uses four workers.",
        "The test used one region.",
        "The test used a fixed input corpus.",
        "The reported build is a prototype.",
        "The test duration was ten minutes.",
    )
    caveats = (
        "Latency and architecture performance describe a synthetic test workload.",
        "Latency and architecture performance exclude network and storage contention.",
    )
    names = ("latency", "architecture", "region", "corpus", "build", "duration")
    text = " ".join((*claims, *caveats))
    source = brief.observations[0].model_copy(
        update={
            "excerpt": text,
            "content_sha256": hashlib.sha256(text.encode()).hexdigest(),
        }
    )
    assessments = tuple(
        brief.assessments[0].model_copy(
            update={
                "assessment_ref": "assessment:" + name,
                "claim": claim,
                "observation_ref": source.observation_ref,
                "supporting_excerpt": claim,
            }
        )
        for name, claim in zip(names, claims, strict=True)
    )
    findings = tuple(
        brief.outcome.findings[0].model_copy(
            update={
                "finding_ref": "finding:" + name,
                "claim": claim,
                "assessment_refs": (assessment.assessment_ref,),
                "uncertainty": caveats[index] if index < 2 else None,
            }
        )
        for index, (name, claim, assessment) in enumerate(
            zip(names, claims, assessments, strict=True)
        )
    )
    brief = brief.model_copy(
        update={
            "outcome": brief.outcome.model_copy(update={"findings": findings, "limitations": ()}),
            "observations": (source,),
            "assessments": assessments,
            "eligibility": "QUALIFIED",
            "review_caveats": (),
        }
    )
    need = context.needs[0].model_copy(update={"brief": brief})
    context = context.model_copy(update={"needs": (need,)})
    qualifications = catalog(brief)
    assert len(qualifications) == 2
    affected = ("finding:latency", "finding:architecture")
    original = proposal_for(context)

    class ScopeModel(FixedAttentionModel):
        async def generate(self, request, output_type):
            corrected = len(self.calls) >= 2
            self.calls.append(request)
            if issubclass(output_type, AttentionReview):
                rejected = not corrected or not accepted
                output = AttentionReviewV02(
                    verdict="REJECT" if rejected else "ACCEPT",
                    summary="Authored scope oracle, not real-model semantic acceptance.",
                    checked_refs=tuple(sorted(attention_refs(context))),
                    checked_qualification_refs=tuple(q.qualification_ref for q in qualifications),
                    objections=tuple(
                        {
                            "severity": "MATERIAL",
                            "category": "OMISSION",
                            "message": "Caveat applies to latency AND architecture.",
                            "context_refs": (q.qualification_ref,),
                        }
                        for q in qualifications
                    )
                    if rejected
                    else (),
                )
            else:
                output = AttentionProposalV02(
                    **original.model_dump(),
                    qualification_coverage=tuple(
                        {
                            "qualification_ref": q.qualification_ref,
                            "scope": "FINDINGS",
                            "finding_refs": affected if corrected else q.minimum_finding_refs,
                            "rationale": "Both use the same qualified synthetic measurement."
                            if corrected
                            else "Initial exclusive origin assignment is incomplete.",
                            "basis_refs": (q.qualification_ref,),
                        }
                        for q in qualifications
                    ),
                )
            from pib.model.models import ModelResponse, ModelUsage

            return ModelResponse(
                output=output.model_dump(mode="json"),
                provider="fixture",
                model="unpaid",
                usage=ModelUsage(),
            )

    model = ScopeModel(context)

    async def check():
        pass

    operation = assess_attention(
        model,
        context,
        decision_ref="atd_six_scope_fixture",
        revalidate=check,
        now=lambda: context.assembled_at,
        qualifications=True,
        qualification_shared_scope=True,
        correction=True,
        correction_admission=check,
    )
    if accepted:
        decision = asyncio.run(operation)
        assert len(decision.proposal.candidates) == 6
        assert all(c.action == "SEND" for c in decision.proposal.candidates)
        assert all(q.finding_refs == affected for q in decision.proposal.qualification_coverage)
        assert decision.review.verdict == "ACCEPT"
        original_input = json.loads(model.calls[0].input_json)
        fresh_input = json.loads(model.calls[3].input_json)
        assert original_input == fresh_input["full_context"]
    else:
        with pytest.raises(ValueError, match="independent review veto"):
            asyncio.run(operation)
    assert len(model.calls) == 4
    feedback = json.loads(model.calls[2].input_json)["independent_review"]
    assert len(feedback["objections"]) == 2


def test_feedback_overflow_declines_before_correction_started_or_dispatch(monkeypatch):
    import pib.agents.research.attention as skill

    context, _ = attention_fixture()
    review = review_for(
        context,
        verdict="REJECT",
        objections=[
            {
                "severity": "MATERIAL",
                "category": "OMISSION",
                "message": "Shared caveat scope.",
                "context_refs": [context.needs[0].need_ref],
            }
        ],
    )
    model = FixedAttentionModel(context, review=review)
    dump = skill.json.dumps

    def oversized(value, *args, **kwargs):
        text = dump(value, *args, **kwargs)
        return (
            text + " " * 192001
            if isinstance(value, dict) and "independent_review" in value
            else text
        )

    monkeypatch.setattr(skill.json, "dumps", oversized)
    events = []

    async def check():
        pass

    async def event(status, data):
        events.append((status, data["reason"]))

    with pytest.raises(ValueError, match="feedback exceeds byte bound"):
        asyncio.run(
            assess_attention(
                model,
                context,
                decision_ref="overflow",
                revalidate=check,
                now=lambda: context.assembled_at,
                correction=True,
                correction_admission=check,
                correction_event=event,
            )
        )
    assert events == [("requested", "ACTIONABLE_REVIEW"), ("declined", "FEEDBACK_OVERFLOW")]
    assert len(model.calls) == 2
