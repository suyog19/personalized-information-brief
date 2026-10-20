"""Scripted boundary evidence, never a claim of model semantic competence."""

import copy
import json
from pathlib import Path

import pytest

from pib.agents.brief_composer import BriefComposer
from pib.agents.research.agent import ResearchAgent, ResearchReviewer
from pib.agents.research.models import ResearchInput
from pib.agents.research.skills import MISSING_INFORMATION_GUIDANCE
from pib.bootstrap.research_execution import research_versions
from pib.core.errors import PortError
from pib.core.final_brief import (
    FinalBriefContent,
    composition_input,
    required_qualifications,
    validate_composition,
    validate_content,
)
from pib.core.research import ResearchPublication
from pib.core.research_review import ResearchCompletion, validate_research_proposal
from pib.runtime.policy import compatible
from tests.integration.test_integrated_research_storage import program
from tests.presentation_support import run
from tests.unit.test_final_brief import ScriptedModel, accepted
from tests.unit.test_research_agent import Model

CORPUS = Path("evals/feedback-adaptation/development/missing-information-v0.1.json")
CASES = json.loads(CORPUS.read_text(encoding="utf-8"))["cases"]


def values(case):
    return ResearchInput.model_validate(case["input"]), ResearchPublication.model_validate(
        case["candidate"]
    )


@pytest.mark.parametrize("case", CASES, ids=lambda c: c["id"])
def test_input_and_projection_preserve_exact_evidence_and_declared_gaps(case):
    context, candidate = values(case)
    # Observe the checkpoint before projection too: it must not hide a declared
    # gap lost in the candidate briefing, even if a critic would label ACCEPT.
    if case["id"] == "declared-gap-dropped":
        with pytest.raises(ValueError, match="omits material outcome limitations"):
            validate_research_proposal(context.intent, candidate, context.observations)
    else:
        validate_research_proposal(context.intent, candidate, context.observations)
    wire = Model(candidate.model_dump(mode="json"))
    result = run(ResearchAgent(model=wire).propose(context, operation_ref="synthetic:propose"))
    assert result.outcome == candidate.outcome
    assert result.assessments == candidate.assessments
    assert result.briefing.findings == candidate.briefing.findings
    assert set(result.outcome.unmet_requirements) <= set(result.briefing.limitations)
    assert set(result.outcome.limitations) <= set(result.briefing.limitations)
    request = wire.calls[0][0]
    payload = json.loads(request.input_json)
    assert payload["intent"] == context.intent.model_dump(mode="json")
    assert payload["observations"] == [o.model_dump(mode="json") for o in context.observations]
    assert payload["history"] == [h.model_dump(mode="json") for h in context.history]
    assert "expected_review" not in payload and "candidate" not in payload
    assert request.instructions.count(MISSING_INFORMATION_GUIDANCE) == 1
    assert request.prompt_version == "synthesis-research-prompt-v0.10"


def test_adaptive_decision_has_guidance_without_forcing_another_stage_or_fetch():
    context, _ = values(CASES[1])
    context = context.model_copy(update={"remaining_actions": 1})
    wire = Model({"action": "finish", "skill": "synthesis", "summary": "Bounded partial"})
    decision = run(ResearchAgent(model=wire).decide(context, operation_ref="synthetic:decide"))
    assert decision.action == "finish"
    assert wire.calls[0][0].instructions.count(MISSING_INFORMATION_GUIDANCE) == 1
    assert wire.calls[0][0].prompt_version == "research-prompt-v0.10"


@pytest.mark.parametrize("world_version", ["v0.2", "v0.3"])
def test_world_synthesis_keeps_same_evidence_semantics_without_knowledge_promotion(world_version):
    context, candidate = values(CASES[1])
    context = context.model_copy(update={"world_knowledge_available": True})
    wire = Model({**candidate.model_dump(mode="json"), "world_knowledge": None})
    result = run(
        ResearchAgent(model=wire, world_synthesis_version=world_version).propose(
            context, operation_ref="synthetic:world"
        )
    )
    assert result.world_knowledge is None
    assert result.outcome == candidate.outcome
    assert wire.calls[0][0].instructions.count(MISSING_INFORMATION_GUIDANCE) == 1


@pytest.mark.parametrize(
    "case", [c for c in CASES if c["expected_review"] == ["QUALIFY"]], ids=lambda c: c["id"]
)
def test_faithful_partial_review_and_final_handoffs_preserve_each_qualification(case):
    context, candidate = values(case)
    reviewer = Model(
        {
            "verdict": "QUALIFY",
            "summary": "Faithful authored partial",
            "caveats": ["Review is bounded to the supplied fictional trials."],
        }
    )
    review = run(
        ResearchReviewer(model=reviewer).review(
            context.intent,
            candidate,
            context.observations,
            operation_ref="synthetic:review",
            assessed_at=context.observed_at,
            history=context.history,
        )
    )
    assert review.publication_disposition == "QUALIFIED"
    supplied = json.loads(reviewer.calls[0][0].input_json)
    assert supplied["proposal"] == candidate.model_dump(mode="json")
    assert supplied["observations"] == [o.model_dump(mode="json") for o in context.observations]
    final_input = composition_input(
        context.intent,
        ResearchCompletion(proposal=candidate, review=review, disposition="QUALIFIED"),
        context.observations,
    )
    uncertainty, limitations, unmet = required_qualifications(final_input)
    content = FinalBriefContent(
        title=candidate.briefing.title,
        summary={
            "text": candidate.briefing.summary,
            "finding_refs": [f.finding_ref for f in candidate.outcome.findings],
        },
        findings=candidate.briefing.findings,
        uncertainties=tuple(sorted(uncertainty)),
        limitations=tuple(sorted(limitations)),
        unresolved_requirements=tuple(sorted(unmet)),
    )
    model = ScriptedModel(
        [
            content.model_dump(mode="json"),
            {"verdict": "ACCEPT", "summary": "Faithful partial", "objections": []},
        ]
    )
    composition = run(
        BriefComposer(model, max_attempts=1).compose(
            final_input, operation_ref="synthetic:final", now=lambda: context.observed_at
        )
    )
    assert validate_composition(final_input, composition) == content
    assert set(candidate.outcome.unmet_requirements) <= set(content.unresolved_requirements)
    for field in ("limitations", "unresolved_requirements"):
        lost = content.model_copy(update={field: ()})
        with pytest.raises(ValueError):
            validate_content(final_input, lost)
        # Even a wrong final ACCEPT label cannot authorize structural loss.
        with pytest.raises(ValueError):
            validate_composition(final_input, accepted(final_input, lost))


@pytest.mark.parametrize(
    "wrong_review",
    [
        {
            "verdict": "ACCEPT",
            "summary": "Wrong label",
            "issues": [
                {
                    "severity": "MATERIAL",
                    "category": "coverage",
                    "summary": "Required gap concealed",
                    "finding_refs": ["finding:1"],
                    "observation_refs": ["source:1"],
                }
            ],
        },
        {"verdict": "REJECT", "summary": "Wrong rejection of a faithful partial"},
    ],
)
def test_adverse_or_material_review_never_bypassed_to_recover_a_score(wrong_review):
    context, candidate = values(CASES[1])
    result = run(
        ResearchReviewer(model=Model(wrong_review)).review(
            context.intent,
            candidate,
            context.observations,
            operation_ref="synthetic:adverse",
            assessed_at=context.observed_at,
        )
    )
    assert result.publication_disposition == "WITHHELD"


def test_declared_unmet_comparison_cannot_be_sufficient_even_with_incorrect_acceptance():
    candidate = copy.deepcopy(CASES[1]["candidate"])
    candidate["outcome"]["assessment"] = "SUFFICIENT"
    with pytest.raises(ValueError, match="sufficient outcome has unmet requirements"):
        ResearchPublication.model_validate(candidate)


def test_new_research_instructions_are_pinned_in_normal_runtime_envelope():
    versions = research_versions(program())
    assert versions.agent_definition == "research-agent-v0.10"
    assert versions.prompt == "research-prompt-v0.10"
    assert versions.capability_versions["evidence-sufficiency"] == "v0.1"
    assert versions.semantic_policy == "independent-research-review-v0.2"
    assert versions.schema_version == "research-decision-v0.4"
    legacy = versions.model_copy(
        update={"agent_definition": "research-agent-v0.5", "prompt": "research-prompt-v0.5"}
    )
    # Retained old records stay readable; unfinished execution cannot silently
    # resume with different research instructions in either direction.
    assert legacy.model_validate_json(legacy.model_dump_json()) == legacy
    for recorded, deployed in ((legacy, versions), (versions, legacy)):
        with pytest.raises(PortError, match="VERSION_INCOMPATIBLE"):
            compatible(recorded, deployed)


def test_assessment_only_and_finding_qualifications_survive_final_handoff():
    case = copy.deepcopy(CASES[1])
    case["candidate"]["assessments"][0]["limitations"] = [
        "The reported Aster count covers only its ten-hour observation window."
    ]
    uncertainty = "The trials do not establish long-term relative reliability."
    case["candidate"]["outcome"]["findings"][0]["uncertainty"] = uncertainty
    case["candidate"]["briefing"]["limitations"].append(uncertainty)
    test_faithful_partial_review_and_final_handoffs_preserve_each_qualification(case)
