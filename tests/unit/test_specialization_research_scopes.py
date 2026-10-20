"""Actual ResearchAgent world/change scopes with scripted domain judgments only."""

import copy
import hashlib
import json

import pytest

from pib.agents.research.agent import ResearchAgent
from pib.agents.research.models import (
    ResearchCandidate,
    ResearchDecision,
    ResearchInput,
    WorldResearchSynthesis,
)
from pib.core.research import ResearchPublication, SourceObservation
from pib.core.world import WorldProposal, WorldRevision
from pib.model.models import ModelResponse, ModelUsage
from pib.specialization import TrustedSpecialization
from pib.specialization.consumption import SkillSelection, SpecializationSession
from pib.specialization.domains import domain_skill_catalog
from tests.presentation_support import canonical, meaning, run
from tests.unit.test_world_comparative_findings import comparison_fixture


def scenario(domain):
    _, original, sources, prior = comparison_fixture()
    if domain == "ai-ml":
        topic = "Follow the corrected Model Vale benchmark result for the adult test population."
        old_account = "Model Vale accuracy was reported as 80% for adults in the 2025 test."
        fresh = "Model Vale correction: adult test accuracy was 60%; the earlier 80% was a typo."
        contrary = "A copied summary still reports Model Vale accuracy as 80% for adults."
        qualification = "This correction does not establish general model superiority."
    else:
        topic = "Follow the corrected final score for the Vale cricket fixture."
        old_account = "Vale fixture secondary report states Team A won by 10 runs."
        fresh = "Vale fixture official scorecard correction: Team A won by 8 runs, not 10."
        contrary = "An earlier syndicated bulletin still states Team A won by 10 runs."
        qualification = "The effective correction instant remains unverified."
    intent = canonical(goal=meaning(topic), subjects=[meaning(domain)])
    prior_body = prior.model_dump(mode="json")
    prior_body["update"]["understanding"] = old_account
    prior_body["update"]["title"] = "Retained scoped original account"
    prior = WorldRevision.model_validate(prior_body)
    current = SourceObservation.model_validate(
        {
            **sources[0].model_dump(),
            "excerpt": fresh,
            "content_sha256": hashlib.sha256(fresh.encode()).hexdigest(),
        }
    )
    alternative = SourceObservation.model_validate(
        {
            **current.model_dump(),
            "observation_ref": "source:contrary",
            "source_url": "https://example.org/contrary-original",
            "tool_operation_ref": "inspect:contrary",
            "excerpt": contrary,
            "content_sha256": hashlib.sha256(contrary.encode()).hexdigest(),
        }
    )
    claim = (
        f"Prior World revision {prior.update.identity_ref}@{prior.revision} "
        f"reported: {old_account} "
        f"The fresh inspected correction states: {fresh} {qualification}"
    )
    body = original.model_dump(mode="json")
    body["outcome"]["findings"][0]["claim"] = claim
    body["briefing"]["summary"] = claim
    body["briefing"]["findings"][0]["text"] = claim
    body["assessments"][0].update(
        claim=claim,
        supporting_excerpt=fresh,
        competing_observation_refs=[alternative.observation_ref],
        limitations=[qualification],
    )
    body["world_knowledge"]["updates"][0].update(
        understanding=claim,
        title="Scoped correction with retained original account",
        change_kinds=["KNOWLEDGE_CHANGE"],
        uncertainty=qualification,
    )
    body["world_knowledge"]["context"] = [prior.model_dump(mode="json")]
    proposal = ResearchPublication.model_validate(body)
    candidate = ResearchCandidate(
        url=alternative.source_url,
        title="Original contrary account to investigate",
        reason="Locator only; compare inspected versions and common origin.",
    )
    context = ResearchInput(
        intent=intent,
        run_ref=proposal.outcome.run_ref,
        remaining_actions=4,
        observed_at=proposal.outcome.evaluated_at,
        observations=(current, alternative),
        candidates=(candidate,),
        world_knowledge_available=True,
        world_context=(prior,),
        new_world_identity_refs=(proposal.world_knowledge.updates[0].identity_ref,),
    )
    wire = proposal.model_dump(mode="json")
    wire["world_knowledge"] = {"updates": wire["world_knowledge"]["updates"]}
    return context, proposal, wire


class ScopedResearchModel:
    def __init__(self, domain, synthesis):
        self.domain, self.synthesis, self.calls = domain, synthesis, []

    async def generate(self, request, output_type):
        self.calls.append((request, output_type))
        if output_type is SkillSelection:
            definitions = request.specialization["catalog"]["definitions"]
            selected = next(d for d in definitions if d["domain_id"] == self.domain)
            reference = TrustedSpecialization.model_validate(selected).reference
            output = {
                "references": [reference.model_dump(mode="json")],
                "rationale": "Scripted scoped domain choice.",
            }
        elif output_type is ResearchDecision:
            output = {
                "action": "retrieve_knowledge",
                "skill": "knowledge",
                "summary": "Compare retained original account with inspected correction.",
                "knowledge_query": {
                    "text": "Exact prior account and scoped correction",
                    "include_history": True,
                    "limit": 2,
                },
            }
        else:
            assert output_type is WorldResearchSynthesis
            output = self.synthesis
        return ModelResponse(
            output=output, provider="scripted", model="no-live-model", usage=ModelUsage()
        )


def setup(domain):
    context, proposal, wire = scenario(domain)
    catalog = domain_skill_catalog()
    # Resolve trusted registry metadata by consumer scope, not a domain router.
    grants = tuple(
        sorted(
            {
                skill_id
                for responsibility, task in (
                    ("understand-world", "investigation"),
                    ("understand-world", "world-interpretation"),
                    ("recognize-meaningful-change", "change-interpretation"),
                )
                for skill_id in catalog.registered_skill_ids(
                    responsibility=responsibility, task_scope=task, purpose="actor"
                )
            }
        )
    )

    async def admitted():
        return None

    session = SpecializationSession(catalog, grants, context_ref="scripted:world", check=admitted)
    model = ScopedResearchModel(domain, wire)
    return context, proposal, session, model


@pytest.mark.parametrize("domain", ["ai-ml", "cricket"])
def test_world_interpretation_guidance_precedes_actual_research_retrieval_choice(domain):
    context, _, session, model = setup(domain)
    decision = run(
        ResearchAgent(model=model, specialization=session).decide(
            context, operation_ref="world:query"
        )
    )
    assert decision.action == "retrieve_knowledge"
    assert decision.knowledge_query.include_history is True
    assert decision.knowledge_query.limit == 2
    assert [schema for _, schema in model.calls] == [
        SkillSelection,
        SkillSelection,
        ResearchDecision,
    ]
    material = model.calls[-1][0]
    world_binding = next(b for b in session.bindings if b.task_scope == "world-interpretation")
    world_definition = next(d for d in world_binding.catalog.definitions if d.domain_id == domain)
    assert world_definition.instructions in material.instructions
    assert world_binding.references == (world_definition.reference,)
    assert decision.specializations == next(
        b.references for b in session.bindings if b.task_scope == "investigation"
    )
    payload = json.loads(material.input_json)
    assert payload["candidates"] == [c.model_dump(mode="json") for c in context.candidates]
    assert payload["observations"] == [o.model_dump(mode="json") for o in context.observations]
    assert payload["world_context"] == [p.model_dump(mode="json") for p in context.world_context]
    assert "Historical research and World Knowledge remain context" in material.instructions


@pytest.mark.parametrize("domain", ["ai-ml", "cricket"])
def test_change_interpretation_guidance_precedes_world_synthesis_and_keeps_freshness_fence(domain):
    context, expected, session, model = setup(domain)
    agent = ResearchAgent(model=model, specialization=session)
    actual = run(agent.propose(context, operation_ref="world:synthesis"))
    assert [schema for _, schema in model.calls] == [
        SkillSelection,
        SkillSelection,
        SkillSelection,
        WorldResearchSynthesis,
    ]
    material = model.calls[-1][0]
    binding = next(b for b in session.bindings if b.task_scope == "change-interpretation")
    selected = next(d for d in binding.catalog.definitions if d.domain_id == domain)
    assert selected.instructions in material.instructions
    assert binding.references == (selected.reference,)
    assert actual.world_knowledge == WorldProposal(
        updates=expected.world_knowledge.updates,
        context=context.world_context,
    )
    assert actual.assessments[0].competing_observation_refs == ("source:contrary",)
    assert {o.observation_ref for o in context.observations} == {"source:1", "source:contrary"}
    assert all(a.observation_ref != "old:source" for a in actual.assessments)
    assert all("old:source" not in f.citation_observation_refs for f in actual.briefing.findings)
    payload = json.loads(material.input_json)
    assert payload["world_context"] == [p.model_dump(mode="json") for p in context.world_context]
    assert payload["observations"] == [o.model_dump(mode="json") for o in context.observations]
    assert payload["candidates"] == [c.model_dump(mode="json") for c in context.candidates]
    # Actual synthesis validation rejects the same historical locator promoted to a
    # current assessment, even after valid specialized instructions were selected.
    invalid = copy.deepcopy(model.synthesis)
    invalid["assessments"][0]["observation_ref"] = "old:source"
    model.synthesis = invalid
    with pytest.raises(ValueError):
        run(agent.propose(context, operation_ref="world:historical-is-not-fresh"))
    assert len([schema for _, schema in model.calls if schema is SkillSelection]) == 3


def test_exhausted_allowance_selects_before_local_finish_and_reuses_pin_for_synthesis():
    context, expected, session, model = setup("ai-ml")
    context = context.model_copy(update={"remaining_actions": 0})
    agent = ResearchAgent(model=model, specialization=session)
    decision = run(agent.decide(context, operation_ref="exhausted:finish"))
    assert decision.action == "finish"
    assert [schema for _, schema in model.calls] == [SkillSelection]
    binding = next(b for b in session.bindings if b.task_scope == "investigation")
    assert decision.specializations == binding.references
    assert decision.specializations
    context = context.model_copy(
        update={
            "specialization_catalog": binding.catalog,
            "selected_specializations": decision.specializations,
        }
    )
    actual = run(agent.propose(context, operation_ref="exhausted:propose"))
    assert actual.outcome == expected.outcome
    assert actual.world_knowledge.context == context.world_context
    assert [schema for _, schema in model.calls] == [
        SkillSelection,
        SkillSelection,
        SkillSelection,
        WorldResearchSynthesis,
    ]
    assert ResearchDecision not in [schema for _, schema in model.calls]
    material = model.calls[-1][0]
    selected = next(d for d in binding.catalog.definitions if d.reference in binding.references)
    assert selected.instructions in material.instructions
    assert material.specialization["selected"] == [
        r.model_dump(mode="json") for r in decision.specializations
    ]
    assert material.specialization["selection_operation_ref"] == binding.selection_operation_ref
    assert json.loads(material.input_json)["selected_specializations"] == [
        r.model_dump(mode="json") for r in decision.specializations
    ]
