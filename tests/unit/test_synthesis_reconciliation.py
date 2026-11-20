"""Scripted synthesis/review controls; these do not establish LLM semantic quality."""

import copy
import hashlib
import json
from pathlib import Path

import pytest

from pib.agents.research import skills
from pib.agents.research.agent import ResearchAgent
from pib.agents.research.models import ResearchHistoryItem
from pib.core.research import ResearchPublication, SourceObservation
from pib.runtime.policy import compatible
from tests.presentation_support import canonical, meaning, run
from tests.unit.test_research_agent import Model, context
from tests.unit.test_research_review import proposal_fixture
from tests.unit.test_research_sufficiency import audit_fixture, reviewed

GAP = "The current supported designation remains unverified."


@pytest.mark.parametrize("world", [None, "v0.2", "v0.3"])
def test_synthesis_versions_match_independently_captured_v016_complete_request_hashes(world):
    pins = json.loads(Path("tests/fixtures/synthesis_reconciliation_versions.json").read_text())
    assert (
        hashlib.sha256(skills.SYNTHESIS_RECONCILIATION_GUIDANCE.encode()).hexdigest()
        == (pins["guidance_sha256"])
    )
    _, proposal, observations = proposal_fixture()
    value = context(observations=observations).model_copy(
        update={"world_knowledge_available": bool(world)}
    )
    model = Model(proposal.model_dump(mode="json"))
    run(
        ResearchAgent(
            model=model,
            synthesis_prompt_version="research-prompt-v0.15",
            world_synthesis_version=world or "v0.3",
        ).propose(value, operation_ref="synthetic:legacy-synthesis")
    )
    assert (
        hashlib.sha256(model.calls[0][0].model_dump_json().encode()).hexdigest()
        == (pins["legacy_request_sha256"][world or "ordinary"])
    )


def fixture(*, closed=False, assessment="PARTIAL"):
    _, proposal, observations = proposal_fixture()
    data = proposal.model_dump(mode="json")
    criterion = "A supported designation requires completion of the stability trial."
    source = observations[0].model_copy(
        update={
            "observation_ref": "source:criteria",
            "tool_operation_ref": "inspect:criteria",
            "excerpt": criterion,
            "content_sha256": hashlib.sha256(criterion.encode()).hexdigest(),
        }
    )
    observations = (*observations, source)
    data["assessments"].append(
        {
            **data["assessments"][0],
            "assessment_ref": "assessment:criteria",
            "observation_ref": source.observation_ref,
            "claim": criterion,
            "supporting_excerpt": criterion,
        }
    )
    data["outcome"]["findings"].append(
        {
            "finding_ref": "finding:criteria",
            "claim": criterion,
            "assessment_refs": ["assessment:criteria"],
            "uncertainty": None,
        }
    )
    data["briefing"]["findings"].append(
        {
            "finding_ref": "finding:criteria",
            "text": criterion,
            "citation_observation_refs": [source.observation_ref],
        }
    )
    data["outcome"].update(
        assessment="SUFFICIENT" if closed else assessment,
        stop_reason="EVIDENCE_SUFFICIENT" if closed else "LIMIT_REACHED",
        unmet_requirements=[] if closed else [GAP],
    )
    if assessment == "INCONCLUSIVE" and not closed:
        data["outcome"]["findings"] = []
        data["briefing"]["findings"] = []
        data["assessments"] = []
        observations = ()
    history = [ResearchHistoryItem(action_ref="step:1", action="finish", summary=GAP)]
    if closed:
        claim = "The fictional system's current designation is supported experimental use."
        later = SourceObservation.model_validate(
            {
                **observations[0].model_dump(mode="json"),
                "observation_ref": "source:later",
                "tool_operation_ref": "inspect:later",
                "source_url": "https://example.org/current-designation",
                "excerpt": claim,
                "content_sha256": hashlib.sha256(claim.encode()).hexdigest(),
            }
        )
        observations = (*observations, later)
        data["assessments"].append(
            {
                **data["assessments"][0],
                "assessment_ref": "assessment:later",
                "observation_ref": later.observation_ref,
                "claim": claim,
                "supporting_excerpt": claim,
            }
        )
        data["outcome"]["findings"].append(
            {
                "finding_ref": "finding:later",
                "claim": claim,
                "assessment_refs": ["assessment:later"],
                "uncertainty": None,
            }
        )
        data["briefing"]["findings"].append(
            {
                "finding_ref": "finding:later",
                "text": claim,
                "citation_observation_refs": [later.observation_ref],
            }
        )
        history.append(
            ResearchHistoryItem(
                action_ref="step:2",
                action="inspect",
                summary="Later inspected support establishes the requested designation.",
                observation_refs=(later.observation_ref,),
            )
        )
    value = context(observations=observations, history=tuple(history))
    value = value.model_copy(
        update={
            "intent": canonical(
                goal=meaning(
                    "Establish the measured result, designation criteria and current designation."
                ),
                subjects=[meaning("A fictional experimental system")],
            )
        }
    )
    return value, data


@pytest.mark.parametrize(
    "closed,assessment", [(False, "PARTIAL"), (False, "INCONCLUSIVE"), (True, "SUFFICIENT")]
)
def test_scripted_open_gap_and_later_closed_gap_preserve_authored_meaning(closed, assessment):
    value, output = fixture(closed=closed, assessment=assessment)
    model = Model(output)
    result = run(ResearchAgent(model=model).propose(value, operation_ref="synthetic:synthesis"))
    assert len(model.calls) == 1
    assert result.outcome.model_dump(mode="json") == output["outcome"]
    assert result.assessments == ResearchPublication.model_validate(output).assessments
    assert (GAP in result.briefing.limitations) == (not closed)
    request = model.calls[0][0]
    assert request.instructions.count(skills.SYNTHESIS_RECONCILIATION_GUIDANCE) == 1
    payload = json.loads(request.input_json)
    assert payload["history"] == [h.model_dump(mode="json") for h in value.history]
    assert payload["observations"] == [o.model_dump(mode="json") for o in value.observations]
    assert payload["intent"] == value.intent.model_dump(mode="json")


def test_typed_contradiction_is_refused_without_relabeling_or_retry():
    value, output = fixture()
    output["outcome"]["assessment"] = "SUFFICIENT"
    model = Model(output)
    with pytest.raises(ValueError, match="sufficient outcome has unmet requirements"):
        run(ResearchAgent(model=model).propose(value, operation_ref="synthetic:invalid"))
    assert len(model.calls) == 1
    assert model.output == output


def test_truthful_current_status_gap_can_receive_independent_qualified_review():
    value, output = fixture()
    result = run(ResearchAgent(model=Model(output)).propose(value, operation_ref="partial"))
    audit = audit_fixture(result, value.observations)
    audit["requirements"].extend(
        [
            {
                "requirement": "The designation criteria",
                "status": "ESTABLISHED",
                "material": True,
                "reported_faithfully": True,
                "observation_refs": ["source:criteria"],
                "explanation": "The criteria state a condition, not its present fulfilment.",
            },
            {
                "requirement": GAP,
                "status": "UNANSWERED",
                "material": True,
                "reported_faithfully": True,
                "observation_refs": [],
                "explanation": "The proposal explicitly retains this current-status limitation.",
            },
        ]
    )
    audit["stopping"] = "LIMITED"
    audit["stopping_reason"] = "The admitted investigation allowance is exhausted."
    _, _, _, review, _, _ = reviewed(
        intent=value.intent,
        proposal=result,
        observations=value.observations,
        audit=audit,
        history=value.history,
        remaining=0,
    )
    assert review.publication_disposition == "QUALIFIED"
    assert result.outcome.assessment == "PARTIAL"
    assert result.outcome.unmet_requirements == (GAP,)


def test_hidden_semantic_gap_requires_independent_review_and_still_withholds():
    value, output = fixture()
    output["outcome"].update(
        assessment="SUFFICIENT", stop_reason="EVIDENCE_SUFFICIENT", unmet_requirements=[]
    )
    proposal = run(ResearchAgent(model=Model(output)).propose(value, operation_ref="synthesis"))
    audit = audit_fixture(proposal, value.observations)
    audit["requirements"].append(
        {
            "requirement": GAP,
            "status": "UNANSWERED",
            "material": True,
            "reported_faithfully": False,
            "observation_refs": [],
            "explanation": "The supported historical claim does not establish present status.",
        }
    )
    _, _, _, review, _, _ = reviewed(
        proposal=proposal, observations=value.observations, audit=audit
    )
    assert review.verdict == "ACCEPT"
    assert review.publication_disposition == "WITHHELD"
    assert any(i.severity == "MATERIAL" for i in review.issues)
    assert not proposal.outcome.unmet_requirements  # Never rewritten by the application.


@pytest.mark.parametrize("world", [None, "v0.2", "v0.3"])
@pytest.mark.parametrize("feedback", [None, "v0.1", "v0.2"])
@pytest.mark.parametrize("personalized", [False, True])
@pytest.mark.parametrize("qualification", [False, True])
def test_legacy_and_current_requests_differ_only_in_synthesis_guidance_and_attribution(
    world, feedback, personalized, qualification
):
    value, output = fixture()
    value = value.model_copy(
        update={
            "world_knowledge_available": bool(world),
            "inspection_feedback_version": feedback,
            "advisory": {"context": "Synthetic authorized context"} if personalized else None,
        }
    )
    captures = []
    for version in (skills.LEGACY_SYNTHESIS_PROMPT_VERSION, skills.SYNTHESIS_PROMPT_VERSION):
        model = Model(copy.deepcopy(output))
        run(
            ResearchAgent(
                model=model,
                synthesis_prompt_version=version,
                world_synthesis_version=world or "v0.3",
                world_attention_boundary=True,
                qualification_provenance=qualification,
                qualification_provenance_version="v0.3",
                quote_source_span=True,
            ).propose(value, operation_ref="synthetic:paired")
        )
        assert len(model.calls) == 1
        captures.append(model.calls[0])
    (old, old_schema), (new, new_schema) = captures
    assert old_schema is new_schema
    assert old.model_dump(exclude={"instructions", "prompt_version"}) == new.model_dump(
        exclude={"instructions", "prompt_version"}
    )
    assert new.instructions.replace(skills.SYNTHESIS_RECONCILIATION_GUIDANCE, "", 1) == (
        old.instructions
    )
    assert new.prompt_version.replace(skills.SYNTHESIS_PROMPT_VERSION, "VERSION", 1) == (
        old.prompt_version.replace(skills.LEGACY_SYNTHESIS_PROMPT_VERSION, "VERSION", 1)
    )


def test_runtime_fences_v016_and_v017_and_invalid_selector_before_dispatch():
    from pib.bootstrap.research_execution import research_versions
    from pib.core.errors import PortError
    from tests.integration.test_integrated_research_storage import program

    current = research_versions(program())
    caps = dict(current.capability_versions)
    assert caps.pop("research-synthesis-reconciliation") == "v0.1"
    old = current.model_copy(
        update={"agent_definition": "research-agent-v0.16", "capability_versions": caps}
    )
    assert old.model_validate_json(old.model_dump_json()) == old
    for before, after in ((old, current), (current, old)):
        with pytest.raises(PortError, match="VERSION_INCOMPATIBLE"):
            compatible(before, after)
    model = Model({})
    with pytest.raises(ValueError, match="unsupported synthesis"):
        ResearchAgent(model=model, synthesis_prompt_version="unknown")
    assert not model.calls
