"""Projection/control-path proofs, not real-model correction-quality acceptance."""

import json
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from pib.agents.research.agent import (
    ResearchAgent,
    research_input_json,
    research_investigation_binding,
)
from pib.agents.research.models import ResearchInput
from pib.application.research_capabilities import component_versions, research_capability_snapshot
from pib.bootstrap.research_execution import _OptionalCorrectionModel
from pib.core.errors import ErrorCategory, PortError
from pib.core.research_correction import ResearchCorrectionFeedback
from pib.core.research_correction_context import (
    MAX_CORRECTION_CONTEXT_BYTES,
    CorrectionContextOverflow,
    ResearchCorrectionContext,
    context_bytes,
    correction_context,
)
from pib.core.research_review import ResearchCompletion, validate_publication_review
from pib.runtime.policy import fail, fingerprint
from tests.presentation_support import canonical, meaning, run
from tests.unit.test_bounded_research_correction import bounded
from tests.unit.test_research_agent import Model
from tests.unit.test_research_review import proposal_fixture
from tests.unit.test_research_sufficiency import audit_fixture, reviewed


def prior_work():
    _, proposal, sources = proposal_fixture()
    audit = audit_fixture(proposal, sources)
    audit["qualifications_preserved"] = False
    intent, proposal, sources, review, context, _ = reviewed(audit=audit)
    original = ResearchCompletion(proposal=proposal, review=review, disposition="WITHHELD")
    feedback = ResearchCorrectionFeedback(
        assessment_ref=review.assessment_ref,
        assessment_fingerprint=fingerprint(review.model_dump(mode="json")),
        issues=review.issues,
    )
    return intent, original, sources, context.model_copy(update={"correction_feedback": feedback})


async def pinned(monkeypatch, mode="repair", *, legacy=False):
    execution, record, sessions, model = await bounded(monkeypatch, mode)
    snapshot = research_capability_snapshot()
    if legacy:
        snapshot["versions"].pop("research-correction-context")
    start = sessions.value.start.model_copy(
        update={
            "input": {
                **sessions.value.start.input,
                "research_capabilities": snapshot,
                "admin_capabilities": {"enable_world_knowledge": True},
            }
        }
    )
    sessions.value = sessions.value.model_copy(update={"start": start})
    return execution, record, sessions, model


def test_complete_prior_relationships_and_actual_audit_without_observation_duplication():
    intent, original, sources, context = prior_work()
    prior = correction_context(intent, original, sources)
    assert prior.findings == original.proposal.outcome.findings
    assert prior.sufficiency == original.review.sufficiency
    assert not prior.sufficiency.qualifications_preserved
    assert prior.review_fingerprint == context.correction_feedback.assessment_fingerprint
    assert prior.proposal_fingerprint == fingerprint(original.proposal.model_dump(mode="json"))
    for assessment, projected in zip(original.proposal.assessments, prior.assessments, strict=True):
        assert projected.observation_ref == assessment.observation_ref
        assert projected.limitations == assessment.limitations
        assert projected.competing_observation_refs == assessment.competing_observation_refs
        assert projected.claim is None or projected.claim == assessment.claim
    projected = prior.model_dump(mode="json")
    assert "supporting_excerpt" not in json.dumps(projected)
    assert "observations" not in projected
    new = context.model_copy(update={"correction_context": prior})
    serialized = research_input_json(new)
    assert len(serialized.encode()) - len(research_input_json(context).encode()) == context_bytes(
        projected
    )
    assert len(serialized.encode()) < MAX_CORRECTION_CONTEXT_BYTES
    assert ResearchInput.model_validate_json(serialized).correction_context == prior
    model = Model(original.proposal.model_dump(mode="json"))
    run(ResearchAgent(model=model).propose(new, operation_ref="correct:measurement"))
    assert json.loads(model.calls[0][0].input_json)["correction_context"] == projected
    reviewer_view, digest = research_investigation_binding(new)
    assert "correction_context" not in reviewer_view
    assert reviewer_view["correction_context_fingerprint"] == fingerprint(projected)
    assert digest != research_investigation_binding(context)[1]


@pytest.mark.parametrize(
    "need,base,second",
    [
        (
            "Compare calibration methods and operating conditions",
            "Fine particles affect calibration at 20 C.",
            "Humidity requires an additional calibration check.",
        ),
        (
            "Choose packaging for dry and moist material",
            "Fine particles can obstruct package vents.",
            "Moisture reduces the tested package's oxygen transmission.",
        ),
    ],
)
def test_lost_qualification_and_composite_attribution_shapes_remain_reviewable(need, base, second):
    _, proposal, sources = proposal_fixture()
    intent = canonical(goal=meaning(need))
    sources = (sources[0].model_copy(update={"excerpt": base}),)
    qualification = (
        "The fine-material condition alone does not establish behavior in high humidity."
    )
    finding = proposal.outcome.findings[0].model_copy(
        update={"claim": base, "uncertainty": qualification}
    )
    proposal = proposal.model_copy(
        update={
            "outcome": proposal.outcome.model_copy(update={"findings": (finding,)}),
            "briefing": proposal.briefing.model_copy(
                update={
                    "summary": base,
                    "limitations": (qualification,),
                    "findings": (proposal.briefing.findings[0].model_copy(update={"text": base}),),
                }
            ),
            "assessments": (
                proposal.assessments[0].model_copy(
                    update={"claim": base, "supporting_excerpt": base}
                ),
            ),
        }
    )
    moisture = sources[0].model_copy(
        update={
            "observation_ref": "source:humidity",
            "tool_operation_ref": "inspect:humidity",
            "excerpt": second,
        }
    )
    sources = (*sources, moisture)
    audit = audit_fixture(proposal, sources)
    audit["target"] = need
    audit["qualifications_preserved"] = False
    audit["requirements"][0]["explanation"] = (
        "Preserve both the measurement scope and the moisture condition."
    )
    intent, proposal, sources, review, context, _ = reviewed(
        proposal=proposal, observations=sources, audit=audit, intent=intent
    )
    original = ResearchCompletion(proposal=proposal, review=review, disposition="WITHHELD")
    feedback = ResearchCorrectionFeedback(
        assessment_ref=review.assessment_ref,
        assessment_fingerprint=fingerprint(review.model_dump(mode="json")),
        issues=review.issues,
    )
    legacy = context.model_copy(update={"correction_feedback": feedback})
    assert qualification not in research_input_json(legacy)
    prior = correction_context(intent, original, sources)
    assert prior.findings[0].uncertainty == qualification
    assert prior.sufficiency.requirements[0].explanation == audit["requirements"][0]["explanation"]
    assert (
        moisture in legacy.observations
    )  # existing second-component evidence is not acquired again
    # A quote-valid, composite correction can still be semantically unsupported.
    # A scripted independent judgment, not a new deterministic entailment rule, vetoes it.
    composite = "Fine or wet material always requires the same intervention."
    changed = proposal.model_copy(
        update={
            "outcome": proposal.outcome.model_copy(
                update={
                    "findings": (
                        finding.model_copy(update={"claim": composite, "uncertainty": None}),
                    )
                }
            ),
            "briefing": proposal.briefing.model_copy(
                update={
                    "summary": composite,
                    "findings": (
                        proposal.briefing.findings[0].model_copy(update={"text": composite}),
                    ),
                }
            ),
            "assessments": (proposal.assessments[0].model_copy(update={"claim": composite}),),
        }
    )
    audit["claims"][0].update(
        supported=False,
        explanation=(
            "The sole cited fine-material passage does not establish the wet-material condition."
        ),
    )
    _, _, _, fresh, _, _ = reviewed(
        proposal=changed, observations=sources, audit=audit, intent=intent
    )
    assert validate_publication_review(intent, changed, sources, fresh) == "WITHHELD"


@pytest.mark.parametrize("mode,disposition", [("repair", "SUPPORTED"), ("persistent", "WITHHELD")])
def test_pinned_correction_survives_checkpoint_and_fresh_review(monkeypatch, mode, disposition):
    async def exercise():
        execution, record, sessions, model = await pinned(monkeypatch, mode)
        first = await execution.step(record)
        original = deepcopy(first.working_state["correction_original"])
        calls = len(model.calls)
        checkpoint = json.loads(json.dumps(first.working_state))
        second = await execution.step(record.model_copy(update={"working_state": checkpoint}))
        assert second.result_ref and sessions.finished.disposition == disposition
        request, _, payload = model.calls[calls]
        prior = payload["correction_context"]
        assert prior["findings"] == original["proposal"]["outcome"]["findings"]
        assert prior["world_updates"] == original["proposal"]["world_knowledge"]["updates"]
        assert "world_context" not in prior and "world_knowledge" not in prior
        assert "-correction-context-v0.1" in request.prompt_version
        assert "not established truth" in request.instructions
        assert model.reviews == 2
        assert len(model.calls) - calls == 2  # same synthesis + fresh independent review
        assert second.working_state["correction_original"] == original
        execution.tools.execute.assert_not_awaited()

    run(exercise())


def test_legacy_snapshot_does_not_inherit_new_context_or_request_version(monkeypatch):
    async def exercise():
        execution, record, sessions, model = await pinned(monkeypatch, legacy=True)
        assert "research-correction-context" not in component_versions(sessions.value.start)
        first = await execution.step(record)
        calls = len(model.calls)
        await execution.step(record.model_copy(update={"working_state": first.working_state}))
        request, _, body = model.calls[calls]
        assert "correction_context" not in body
        assert "-retained-correction-v0.1" in request.prompt_version
        assert "prior work, not established truth" not in request.instructions

    run(exercise())


@pytest.mark.parametrize("version", ["v0.2", "fabricated", None])
def test_unsupported_correction_context_pin_is_rejected(version):
    from tests.unit.test_research_product_service import service_fixture

    _, record, _, _, _, _, _, _ = service_fixture()
    snapshot = research_capability_snapshot()
    snapshot["versions"]["research-correction-context"] = version
    start = record.start.model_copy(update={"input": {"research_capabilities": snapshot}})
    with pytest.raises(PortError, match="RESEARCH_CAPABILITY_VERSION_UNSUPPORTED"):
        component_versions(start)


@pytest.mark.parametrize("kind", ["stale", "unknown", "revoked"])
def test_stale_and_unauthorized_prior_references_fail_closed(kind):
    intent, original, sources, context = prior_work()
    prior = correction_context(intent, original, sources).model_dump(mode="json")
    if kind == "stale":
        prior["review_fingerprint"] = "b" * 64
    elif kind == "unknown":
        prior["assessments"][0]["observation_ref"] = "observation:fabricated"
    else:
        context = context.model_copy(update={"observations": ()})
    with pytest.raises(ValueError):
        ResearchInput.model_validate(
            {**context.model_dump(mode="json"), "correction_context": prior}
        )
    with pytest.raises(ValueError):
        correction_context(intent, original, ())


@pytest.mark.parametrize("text", ["x" * 8000, "\U0001f600" * 8000], ids=["ascii", "unicode"])
def test_whole_context_bound_never_truncates_a_material_qualification(text):
    intent, original, sources, _ = prior_work()
    body = correction_context(intent, original, sources).model_dump(mode="json")
    body["limitations"] = [text] * 10
    assert context_bytes(body) > MAX_CORRECTION_CONTEXT_BYTES
    with pytest.raises(ValueError, match="escaped JSON bound"):
        ResearchCorrectionContext.model_validate(body)


def test_complete_valid_unicode_prior_work_is_declined_instead_of_clipped():
    _, proposal, sources = proposal_fixture()
    proposal = proposal.model_copy(
        update={"briefing": proposal.briefing.model_copy(update={"summary": "\U0001f600" * 3000})}
    )
    audit = audit_fixture(proposal, sources)
    audit["qualifications_preserved"] = False
    intent, proposal, sources, review, _, _ = reviewed(proposal=proposal, audit=audit)
    with pytest.raises(CorrectionContextOverflow):
        correction_context(
            intent,
            ResearchCompletion(proposal=proposal, review=review, disposition="WITHHELD"),
            sources,
        )


def test_legacy_request_has_baseline_79cc9ec_fingerprint():
    _, original, _, context = prior_work()
    model = Model(original.proposal.model_dump(mode="json"))
    run(
        ResearchAgent(model=model, synthesis_prompt_version="research-prompt-v0.15").propose(
            context, operation_ref="correct:legacy"
        )
    )
    # Independently compared against the baseline agent's entire ModelRequest.
    assert (
        fingerprint(model.calls[0][0].model_dump(mode="json"))
        == "08b0f158b2eaedce2070c1a13c44f758e00437aa4191e0101053fc7c5572b984"
    )


def test_oversized_projection_declines_before_correction_dispatch(monkeypatch):
    async def exercise():
        execution, record, sessions, model = await pinned(monkeypatch)

        def overflow(*args):
            raise CorrectionContextOverflow("complete material context exceeds bound")

        monkeypatch.setattr("pib.bootstrap.research_execution.correction_context", overflow)
        result = await execution.step(record)
        assert result.result_ref and sessions.finished.disposition == "WITHHELD"
        assert model.reviews == 1
        assert "correction_original" not in result.working_state
        assert any(e.data.get("reason") == "CONTEXT_BOUND" for e in sessions.events)

    run(exercise())


@pytest.mark.parametrize("receipt", [None, "STARTED", "SUCCEEDED", "AMBIGUOUS"])
def test_profile_input_refusal_only_declines_a_provably_unclaimed_operation(receipt):
    async def exercise():
        repository = SimpleNamespace(operation=AsyncMock(return_value=receipt))
        model = SimpleNamespace(
            generate=AsyncMock(
                side_effect=fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "MODEL_INPUT_CAPACITY")
            )
        )
        protected = _OptionalCorrectionModel(model, repository, "owner", "run")
        request = SimpleNamespace(operation_ref="step:propose")
        with pytest.raises(
            PortError,
            match="MODEL_INPUT_CAPACITY" if receipt else "CORRECTION_CAPACITY_INPUT_BOUND",
        ):
            await protected.generate(request, ResearchInput)
        repository.operation.assert_awaited_once_with("owner", "run", "step:propose")
        assert model.generate.await_count == 1

    run(exercise())


def test_context_does_not_force_claim_preservation_or_bypass_review():
    intent, original, sources, context = prior_work()
    prior = correction_context(intent, original, sources)
    # A justified inconclusive narrowing/removal remains a legal model proposal.
    proposal = original.proposal.model_dump(mode="json")
    proposal["outcome"].update(
        assessment="INCONCLUSIVE", findings=[], unmet_requirements=["Unresolved comparison"]
    )
    proposal["briefing"].update(findings=[], summary="No supported comparison established.")
    model = Model(proposal)
    result = run(
        ResearchAgent(model=model).propose(
            context.model_copy(update={"correction_context": prior}),
            operation_ref="correction:propose",
        )
    )
    assert not result.outcome.findings
    assert len(model.calls) == 1
    assert "narrow or remove" in model.calls[0][0].instructions


@pytest.mark.parametrize("new_pin", [False, True], ids=["legacy", "context-v1"])
def test_correction_after_evaluated_gap_owns_its_optional_refusal(monkeypatch, new_pin):
    from pib.agents.research.models import ResearchDecision
    from pib.core.research import ResearchPublication
    from pib.model.capacity import input_bytes as actual_bytes
    from tests.unit.test_evidence_gap_recovery import configured

    async def exercise():
        execution, record, sessions, model, tools = await configured(
            monkeypatch, "search", capacity="v0.2", gap_version="v0.2"
        )
        if not new_pin:
            sessions.value.start.input["research_capabilities"]["versions"].pop(
                "research-correction-context"
            )

        def gateway(**kwargs):
            class Checked:
                async def generate(self, request, output_type):
                    if kwargs.get("admission_check"):
                        await kwargs["admission_check"](request, output_type)
                    return await kwargs["provider"].generate(request, output_type)

            return Checked()

        monkeypatch.setattr("pib.bootstrap.research_execution.DurableModelGateway", gateway)
        original = model.generate

        async def generate(request, output_type):
            response = await original(request, output_type)
            body = json.loads(request.input_json)
            if issubclass(output_type, ResearchDecision) and body.get("gap_recovery"):
                if model.decisions > 2:
                    response.output.clear()
                    response.output.update(
                        action="finish", skill="synthesis", summary="Stop after targeted search."
                    )
                else:
                    response.output["requirement_refs"] = [
                        next(
                            r["requirement_ref"]
                            for r in body["gap_recovery"]["requirements"]
                            if r["requirement_ref"]
                        )
                    ]
            elif output_type is not ResearchPublication and model.reviews == 2:
                response.output.update(
                    verdict="REJECT",
                    issues=[
                        {
                            "severity": "MATERIAL",
                            "category": "support",
                            "summary": "Narrow the material conclusion to retained evidence.",
                            "finding_refs": [
                                body["proposal"]["outcome"]["findings"][0]["finding_ref"]
                            ],
                            "observation_refs": [body["observations"][0]["observation_ref"]],
                        }
                    ],
                )
            return response

        model.generate = generate
        for _ in range(4):
            step = await execution.step(record)
            record = record.model_copy(
                update={"working_state": json.loads(json.dumps(step.working_state))}
            )
            if record.working_state.get("correction_original"):
                break
        assert record.working_state["gap_recovery_evaluated"] is True
        assert len(tools) == 1 and model.reviews == 2
        latest_reviewed = deepcopy(record.working_state["correction_original"])
        calls = len(model.calls)

        # Both routes receive an unpaid whole-request refusal, not a provider error.
        def bound(request, output_type):
            if json.loads(request.input_json).get("correction_feedback"):
                return 240001
            return actual_bytes(request, output_type)

        monkeypatch.setattr("pib.bootstrap.research_execution.input_bytes", bound)
        if new_pin:
            result = await execution.step(record)
            assert result.result_ref
            assert sessions.finished.model_dump(mode="json") == latest_reviewed
            assert result.working_state["correction_declined"] == "CORRECTION_CAPACITY_INPUT_BOUND"
        else:
            with pytest.raises(PortError, match="GAP_CAPACITY_INPUT_BOUND"):
                await execution.step(record)
        assert len(model.calls) == calls and len(tools) == 1  # no paid retry or extra pass

    run(exercise())
