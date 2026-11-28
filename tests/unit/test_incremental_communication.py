"""Development replays of the communication boundary, using synthetic decisions."""

import asyncio
import json
from datetime import timedelta

import pytest

from pib.agents.research.attention import assess_attention
from pib.core.attention import AttentionReviewV03, Exposure, attention_selection
from pib.core.errors import ErrorCategory, PortError
from pib.core.final_brief import (
    FinalBriefContent,
    rendering_package,
    validate_composition,
    validate_selected_content,
)
from pib.core.research import ResearchAssessment, StopReason
from pib.runtime.policy import fail
from tests.unit.test_attention import attention_fixture, proposal_for, review_for
from tests.unit.test_brief_rendering import ACCEPT, compose, rendered
from tests.unit.test_final_brief import ScriptedModel

PACKAGE = "brief-rendering-package-v0.4"
OLD_RESULT = "The earlier study reported a 19% increase."
EVIDENCE_LIMIT = "The earlier study was not reinspected in this investigation."
COMPARISON_LIMIT = "The current inspection did not reach a comparable issue-resolution score."


def comparison_case(kind, *, followup=True, prior_finding=True):
    context, content = attention_fixture()
    need = context.needs[0]
    brief = need.brief
    prior = brief.outcome.findings[0].model_copy(
        update={"finding_ref": "finding:prior-result", "claim": OLD_RESULT}
    )
    findings = (
        (*brief.outcome.findings, prior) if followup and prior_finding else brief.outcome.findings
    )
    limitations = (f"{EVIDENCE_LIMIT} {OLD_RESULT}",) if kind == "UPDATE" else ()
    if kind == "INCONCLUSIVE":
        limitations = (COMPARISON_LIMIT,)
    outcome = brief.outcome.model_copy(
        update={
            "findings": findings,
            "limitations": limitations,
            "assessment": ResearchAssessment.PARTIAL
            if limitations
            else ResearchAssessment.SUFFICIENT,
            "stop_reason": StopReason.EVIDENCE_INSUFFICIENT
            if kind == "INCONCLUSIVE"
            else StopReason.EVIDENCE_SUFFICIENT,
            "unmet_requirements": ("Whether the result changed remains open.",)
            if kind == "INCONCLUSIVE"
            else (),
        }
    )
    brief = brief.model_copy(
        update={
            "outcome": outcome,
            "reviewed_investigation_summary": (
                "Complete matched comparison of the relevant source showed the same result."
                if kind == "NO_MEANINGFUL_CHANGE"
                else "Separate current evidence and the scope of the earlier results."
            ),
            "eligibility": "QUALIFIED" if limitations else "SUPPORTED",
        }
    )
    need = need.model_copy(update={"brief": brief})
    exposure = Exposure(
        brief_ref="brief:baseline",
        run_ref="run:baseline",
        finding_refs=("candidate:baseline",),
        same_intent_version=True,
        published_at=context.assembled_at - timedelta(days=1),
    )
    return (
        context.model_copy(
            update={
                "needs": (need,),
                "exposures": (exposure,) if followup else (),
                "qualification_catalog_version": "qualification-catalog-v0.3",
            }
        ),
        content,
    )


def model_decides(context, kind, *, retain_context=False, protected=False, silent=False):
    from pib.agents.research.attention import semantic_attention_input

    current = context.needs[0]
    proposal = proposal_for(
        context, "SUPPRESS" if silent else "SEND", "SILENT" if silent else "SEND"
    )
    data = proposal.model_dump(mode="json")
    rows = semantic_attention_input(context, qualifications=True)["qualification_catalog"]
    coverage = []
    omissions = []
    for row in rows:
        ref = row["qualification_ref"]
        minimum = row["minimum_finding_refs"]
        judgment = {
            "scope": "FINDINGS" if minimum else "GLOBAL",
            "finding_refs": minimum,
            "basis_refs": [ref],
            "rationale": "Preserve the applicable scope of the evidence.",
        }
        if row["text"] == f"{EVIDENCE_LIMIT} {OLD_RESULT}":
            coverage.append(
                {
                    "qualification_ref": ref,
                    "scope": "PARTITIONED",
                    "parts": [
                        {**judgment, "text": EVIDENCE_LIMIT},
                        {**judgment, "text": OLD_RESULT},
                    ],
                }
            )
            if not retain_context:
                omissions.append({"qualification_ref": ref, "part_index": 1})
        else:
            coverage.append({"qualification_ref": ref, **judgment})
    refs = [
        f.finding_ref
        for f in current.brief.outcome.findings
        if protected and f.finding_ref == "finding:prior-result"
    ]
    if kind or silent:
        data["needs"][0].update(
            policy_status="ASSESSED",
            policy_basis_refs=[current.brief.intent.canonical_ref],
            communication_obligation="OPTIONAL" if silent else "REQUIRED",
            protected_finding_refs=refs,
        )
    if kind:
        for candidate in data["candidates"]:
            _, finding = context.candidates[candidate["candidate_ref"]]
            if finding not in refs and (kind != "UPDATE" or finding == "finding:prior-result"):
                candidate["action"] = "SUPPRESS"
    data["needs"][0]["incremental"] = (
        {
            "kind": kind,
            "baseline_brief_ref": "brief:baseline",
            "observation_refs": [current.brief.observations[0].observation_ref],
            "omitted_historical_parts": omissions,
        }
        if kind
        else None
    )
    return {
        **data,
        "qualification_coverage": coverage,
    }, AttentionReviewV03(
        **review_for(context).model_dump(),
        checked_qualification_refs=tuple(q["qualification_ref"] for q in rows),
    ).model_dump(mode="json")


def select(context, proposal, review):
    async def check():
        pass

    model = ScriptedModel([proposal, review])
    decision = asyncio.run(
        assess_attention(
            model,
            context,
            decision_ref="attention:comparison",
            now=lambda: context.assembled_at,
            revalidate=check,
            qualifications=True,
            qualification_partitions=True,
            qualification_mechanical_coverage=True,
            commitment_authority=True,
            incremental_communication=True,
        )
    )
    assert model.requests[0].prompt_version == "attention-proposal-v0.16-commitment-authority-v0.1"
    assert model.requests[1].prompt_version == "attention-review-v0.15-commitment-authority-v0.1"
    return attention_selection(context.needs[0], decision)


def render_case(brief, selection, content, review=ACCEPT):
    package = rendering_package(brief, selection, version=PACKAGE)
    result, model = compose(
        brief,
        selection,
        [rendered(package, content), review],
        attempts=2,
        version=PACKAGE,
        writing="v0.3",
    )
    assert len(model.requests) == 2
    assert result.prompt_version == "brief-composition-v0.18"
    assert result.fidelity_version == "brief-fidelity-v0.18"
    return result, model


@pytest.mark.parametrize("prior_finding", [True, False])
def test_incremental_update_publishes_new_finding_and_only_material_part_of_mixed_caveat(
    prior_finding,
):
    context, original = comparison_case("UPDATE", prior_finding=prior_finding)
    need = context.needs[0]
    selection = select(context, *model_decides(context, "UPDATE"))
    assert selection.selected_refs == {"finding:1"}
    content = original.model_copy(update={"limitations": (EVIDENCE_LIMIT,)})
    result, model = render_case(need.brief, selection, content)
    assert validate_composition(need.brief, result) == content
    assert OLD_RESULT not in model.requests[0].input_json
    assert OLD_RESULT in model.requests[1].input_json
    for bad in ((), (EVIDENCE_LIMIT, OLD_RESULT), (f"{EVIDENCE_LIMIT} {OLD_RESULT}",)):
        with pytest.raises(ValueError):
            validate_selected_content(
                need.brief, content.model_copy(update={"limitations": bad}), selection
            )


def test_required_historical_result_and_qualification_stay_in_supported_comparison():
    context, original = comparison_case("UPDATE")
    brief = context.needs[0].brief
    selection = select(
        context, *model_decides(context, "UPDATE", retain_context=True, protected=True)
    )
    assert selection.protected_finding_refs == ("finding:prior-result",)
    assert selection.selected_refs == {"finding:1", "finding:prior-result"}
    comparison = original.findings[0].model_copy(
        update={"finding_ref": "finding:prior-result", "text": OLD_RESULT}
    )
    content = original.model_copy(
        update={
            "findings": (*original.findings, comparison),
            "limitations": (f"{EVIDENCE_LIMIT} {OLD_RESULT}",),
        }
    )
    result, _ = render_case(brief, selection, content)
    assert validate_composition(brief, result) == content


@pytest.mark.parametrize("kind", ["NO_MEANINGFUL_CHANGE", "INCONCLUSIVE"])
def test_requested_acknowledgment_can_publish_with_no_findings(kind):
    context, _ = comparison_case(kind)
    brief = context.needs[0].brief
    selection = select(context, *model_decides(context, kind))
    assert not selection.selected_refs
    assert brief.outcome.findings  # There is still an independently evaluated research record.
    content = FinalBriefContent(
        title="Latest investigation",
        summary={
            "text": "The matched evidence showed no significant change."
            if kind == "NO_MEANINGFUL_CHANGE"
            else "The evidence was insufficient to establish whether the result changed.",
            "finding_refs": [],
        },
        findings=(),
        limitations=brief.outcome.limitations,
        unresolved_requirements=brief.outcome.unmet_requirements,
    )
    result, model = render_case(brief, selection, content)
    assert validate_composition(brief, result) == content
    permitted = json.loads(model.requests[0].input_json)["rendering_package"][
        "authorized_rendering_context"
    ]
    assert permitted["incremental_outcome"] == kind
    assert not permitted["selected_findings"]
    assert brief.reviewed_investigation_summary not in model.requests[0].input_json
    assert brief.reviewed_investigation_summary in model.requests[1].input_json


@pytest.mark.parametrize(
    "defect", ["missing-coverage", "unknown-baseline", "uninspected", "review-veto"]
)
def test_suppression_alone_or_invalid_decision_does_not_authorize_no_update(defect):
    context, _ = comparison_case(
        "INCONCLUSIVE" if defect == "missing-coverage" else "NO_MEANINGFUL_CHANGE"
    )
    proposal, review = model_decides(context, "NO_MEANINGFUL_CHANGE")
    acknowledgment = proposal["needs"][0]["incremental"]
    if defect == "unknown-baseline":
        acknowledgment["baseline_brief_ref"] = "unpublished"
    if defect == "uninspected":
        acknowledgment["observation_refs"] = ["discovery-candidate"]
    if defect == "review-veto":
        review["verdict"] = "REJECT"
    with pytest.raises(ValueError):
        select(context, proposal, review)


def test_earlier_version_receipt_cannot_authorize_a_no_change_comparison():
    context, _ = comparison_case("NO_MEANINGFUL_CHANGE")
    earlier = context.exposures[0].model_copy(update={"same_intent_version": False})
    context = context.model_copy(update={"exposures": (earlier,)})
    with pytest.raises(ValueError, match="eligible same-version baseline"):
        select(context, *model_decides(context, "NO_MEANINGFUL_CHANGE"))


def test_fidelity_veto_does_not_fall_back_to_no_update_or_retry():
    context, _ = comparison_case("NO_MEANINGFUL_CHANGE")
    brief = context.needs[0].brief
    selection = select(context, *model_decides(context, "NO_MEANINGFUL_CHANGE"))
    content = FinalBriefContent(
        title="Latest investigation",
        summary={"text": "Nothing changed anywhere.", "finding_refs": []},
        findings=(),
    )
    review = {
        "verdict": "REJECT",
        "summary": "Strengthened the conclusion beyond the evidence reviewed.",
        "objections": [
            {
                "severity": "MATERIAL",
                "category": "CERTAINTY",
                "message": "Unbounded conclusion.",
                "context_refs": [brief.research_review_ref],
            }
        ],
    }
    result, _ = render_case(brief, selection, content, review)
    assert result.disposition == "WITHHELD"
    with pytest.raises(ValueError, match="withheld"):
        validate_composition(brief, result)


def test_fidelity_technical_failure_preserves_the_error_without_a_no_update_fallback():
    from pib.agents.brief_composer import BriefComposer

    context, _ = comparison_case("NO_MEANINGFUL_CHANGE")
    brief = context.needs[0].brief
    selection = select(context, *model_decides(context, "NO_MEANINGFUL_CHANGE"))
    content = FinalBriefContent(
        title="Latest investigation",
        summary={"text": "No significant change in the compared evidence.", "finding_refs": []},
        findings=(),
    )

    class FailedReview(ScriptedModel):
        async def generate(self, request, output_type):
            if self.requests:
                self.requests.append(request)
                raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "MODEL_CALL_LIMIT")
            return await super().generate(request, output_type)

    package = rendering_package(brief, selection, version=PACKAGE)
    model = FailedReview([rendered(package, content)])
    with pytest.raises(PortError, match="MODEL_CALL_LIMIT"):
        asyncio.run(
            BriefComposer(
                model,
                rendering_contract_enabled=True,
                rendering_package_version=PACKAGE,
                selected_writing_version="v0.3",
            ).compose(
                brief,
                selection=selection,
                operation_ref="failed-review",
                now=lambda: context.assembled_at,
            )
        )
    assert len(model.requests) == 2


def test_initial_and_optional_silence_keep_their_existing_selection_behavior():
    context, content = comparison_case(None, followup=False)
    selection = select(context, *model_decides(context, None))
    brief = context.needs[0].brief
    assert selection.incremental is None
    result, _ = render_case(brief, selection, content)
    assert validate_composition(brief, result) == content
    context, _ = comparison_case(None)
    selection = select(context, *model_decides(context, None, silent=True))
    assert not selection.communicate and selection.incremental is None
    with pytest.raises(ValueError, match="selected communication"):
        rendering_package(context.needs[0].brief, selection, version=PACKAGE)
