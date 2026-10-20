"""Consumer scope wiring; recording sessions are not semantic-quality evidence.

Shared consumption/lifecycle tests and durable journeys establish the wrapper's
selection and attribution behavior. These checks isolate role separation at the
actual semantic callers while retaining their existing output/veto contracts.
"""

import json
from pathlib import Path

import pytest

from pib.agents.brief_composer import BriefComposer
from pib.agents.intent_formation.agent import IntentFormationAgent
from pib.agents.research.attention import assess_attention
from pib.agents.research.fulfilment import assess_fulfilment
from pib.bootstrap.settings import Settings
from pib.evaluation.corpus import load_corpus
from pib.evaluation.dev_adapters import DevelopmentMemory, DevelopmentTelemetry
from pib.evaluation.semantic_smoke import scenario_input
from pib.model.models import ModelResponse, ModelUsage
from pib.specialization import SkillApproval, SpecializationCatalog
from pib.specialization.domains import (
    DOMAIN_SPECIALIZATIONS,
    LEGACY_AI_ML_RESEARCH,
    domain_skill_catalog,
)
from tests.presentation_support import run
from tests.unit.test_attention import FixedAttentionModel, attention_fixture
from tests.unit.test_final_brief import ScriptedModel as BriefModel
from tests.unit.test_final_brief import fixture as brief_fixture
from tests.unit.test_research_agent import Model
from tests.unit.test_semantic_agent import ScriptedModel, formed, review


class RecordingSession:
    def __init__(self):
        self.scopes = []

    def model(self, provider, *, responsibility, task_scope, evaluator=False):
        marker = (responsibility, task_scope, evaluator)
        calls = self.scopes

        class Scoped:
            async def generate(self, request, output_type):
                calls.append(marker)
                return await provider.generate(request, output_type)

        return Scoped()


def test_intent_author_and_fidelity_scopes_preserve_existing_proposal_contract():
    scenario = load_corpus(Path("evals/intent-formation/corpus-v0.1/scenarios-v0.1.jsonl"))[0]
    value = scenario_input(scenario, Settings(model="fixture"))
    model = ScriptedModel([formed(), review()])
    session = RecordingSession()
    agent = IntentFormationAgent(
        model=model,
        memory=DevelopmentMemory(scenario, value.principal),
        telemetry=DevelopmentTelemetry(),
        specialization=session,
    )
    result = run(agent.step(value))
    assert session.scopes == [
        ("understand-need", "intent-formation", False),
        ("understand-need", "intent-evaluation", True),
    ]
    assert result.decision.proposal.fidelity_review.status == "PASS"
    assert result.decision.proposal.semantic_payload == result.working_intent
    assert all("principal" not in json.loads(request.input_json) for request, _ in model.calls)


def test_planning_consumes_only_its_admitted_responsibility():
    model = Model(
        {
            "assessment": "BLOCKED",
            "explanation": "Timezone unspecified.",
            "strategy": "Await authorized clarification.",
            "required_capabilities": [],
            "limitations": [],
            "recurrence": None,
            "basis_refs": ["turn:current"],
        }
    )
    session = RecordingSession()
    result = run(assess_fulfilment(model, "{}", "planning:1", specialization=session))
    assert result.assessment == "BLOCKED"
    assert session.scopes == [("plan-fulfilment", "planning", False)]


def test_attention_reviewer_consumes_separate_evaluator_scope():
    context, _ = attention_fixture()
    model = FixedAttentionModel(context)
    session = RecordingSession()

    async def check():
        pass

    decision = run(
        assess_attention(
            model,
            context,
            decision_ref="attention:scoped",
            revalidate=check,
            now=lambda: context.assembled_at,
            specialization=session,
        )
    )
    assert decision.review.verdict == "ACCEPT"
    assert session.scopes == [
        ("decide-what-matters", "attention", False),
        ("decide-what-matters", "attention-evaluation", True),
    ]


def test_brief_author_and_fidelity_use_distinct_scopes_and_retain_veto():
    value, content = brief_fixture()
    model = BriefModel(
        [
            content.model_dump(mode="json"),
            {
                "verdict": "REJECT",
                "summary": "Unsupported certainty must still veto a specialized composition.",
                "objections": [
                    {
                        "severity": "MATERIAL",
                        "category": "CERTAINTY",
                        "message": "Unsupported strengthening.",
                        "context_refs": ["finding:1"],
                    }
                ],
            },
        ]
    )
    session = RecordingSession()
    result = run(
        BriefComposer(model, specialization=session, max_attempts=1).compose(
            value, operation_ref="brief:scoped", now=lambda: value.outcome.evaluated_at
        )
    )
    assert result.disposition == "WITHHELD"
    assert session.scopes == [
        ("decide-what-matters", "brief-composition", False),
        ("decide-what-matters", "brief-evaluation", True),
    ]


def consumer_run(kind, session, model_transform=lambda model: model):
    """Execute real semantic consumers; only their model responses are scripted."""
    if kind == "intent":
        scenario = load_corpus(Path("evals/intent-formation/corpus-v0.1/scenarios-v0.1.jsonl"))[0]
        value = scenario_input(scenario, Settings(model="fixture"))
        value = value.model_copy(update={"agent_run_id": "00000000-0000-0000-0000-000000000123"})
        model = ScriptedModel([formed(), review()])
        model = model_transform(model)
        result = run(
            IntentFormationAgent(
                model=model,
                memory=DevelopmentMemory(scenario, value.principal),
                telemetry=DevelopmentTelemetry(),
                specialization=session,
            ).step(value)
        )
        return result, [request for request, _ in model.calls]
    if kind == "planning":
        model = Model(
            {
                "assessment": "BLOCKED",
                "explanation": "Timezone unspecified.",
                "strategy": "Await authorized clarification.",
                "required_capabilities": [],
                "limitations": [],
                "recurrence": None,
                "basis_refs": ["turn:current"],
            }
        )
        model = model_transform(model)
        result = run(assess_fulfilment(model, "{}", "planning:optional", specialization=session))
        return result, [request for request, _ in model.calls]
    if kind == "attention":
        context, _ = attention_fixture()
        model = FixedAttentionModel(context)
        model = model_transform(model)

        async def check():
            pass

        result = run(
            assess_attention(
                model,
                context,
                decision_ref="attention:optional",
                revalidate=check,
                now=lambda: context.assembled_at,
                specialization=session,
            )
        )
        return result, model.calls
    value, content = brief_fixture()
    model = BriefModel(
        [
            content.model_dump(mode="json"),
            {"verdict": "ACCEPT", "summary": "Faithful controlled brief.", "objections": []},
        ]
    )
    model = model_transform(model)
    result = run(
        BriefComposer(model, specialization=session).compose(
            value, operation_ref="brief:optional", now=lambda: value.outcome.evaluated_at
        )
    )
    return result, model.requests


@pytest.mark.parametrize("kind", ["intent", "planning", "attention", "brief"])
@pytest.mark.parametrize("portfolio", ["empty", "research-only"])
def test_actual_empty_scope_session_preserves_generic_calls_and_material_input(kind, portfolio):
    from pib.specialization.consumption import SpecializationSession

    catalog = SpecializationCatalog()
    grants = ()
    if portfolio == "research-only":
        definition = LEGACY_AI_ML_RESEARCH
        catalog.register(
            definition,
            SkillApproval(
                reference=definition.reference,
                approved_by="scripted-research-only-configuration",
                independent_evaluation_refs=("scripted-optionality-control",),
            ),
        )
        catalog.activate(definition.reference)
        grants = (definition.skill_id,)

    async def check():
        pass

    session = SpecializationSession(catalog, grants, context_ref="consumer:optional", check=check)
    baseline, original = consumer_run(kind, None)
    result, requests = consumer_run(kind, session)
    assert len(requests) == len(original) == (1 if kind == "planning" else 2)
    assert result == baseline
    for actual, expected in zip(requests, original, strict=True):
        assert actual.operation_ref == expected.operation_ref
        assert actual.instructions == expected.instructions
        assert actual.input_json == expected.input_json
        assert actual.output_schema_version == expected.output_schema_version


@pytest.mark.parametrize("kind", ["intent", "planning", "attention", "brief"])
@pytest.mark.parametrize("select", [True, False], ids=["select-skill", "generic-choice"])
def test_actual_scoped_session_selects_before_material_work_and_separates_critics(kind, select):
    from pib.specialization.consumption import SkillSelection, SpecializationSession

    async def check():
        pass

    catalog = domain_skill_catalog()
    session = SpecializationSession(
        catalog,
        tuple(item.skill_id for item in DOMAIN_SPECIALIZATIONS),
        context_ref="consumer:scoped",
        check=check,
    )
    observed = []

    def instrument(provider):
        class SelectingModel:
            def __getattr__(self, name):
                return getattr(provider, name)

            async def generate(self, request, output_type):
                observed.append((request, output_type))
                if output_type is SkillSelection:
                    payload = json.loads(request.input_json)
                    entries = payload["eligible_specialization_skills"]
                    references = [entries[0]["reference"]] if select else []
                    return ModelResponse(
                        output={
                            "references": references,
                            "rationale": "Scripted eligibility control.",
                        },
                        provider="scripted",
                        model="fixture",
                        usage=ModelUsage(),
                    )
                return await provider.generate(request, output_type)

        return SelectingModel()

    baseline, _ = consumer_run(kind, None)
    result, material = consumer_run(kind, session, instrument)
    assert result == baseline
    assert len(observed) == 2 * len(material) == (2 if kind == "planning" else 4)
    assert len(session.bindings) == len(material)
    definitions = {item.reference: item for item in DOMAIN_SPECIALIZATIONS}
    for index, binding in enumerate(session.bindings):
        selected_call, material_call = observed[2 * index : 2 * index + 2]
        assert selected_call[1] is SkillSelection
        assert material_call[1] is not SkillSelection
        assert binding.evaluator == binding.task_scope.endswith("-evaluation")
        assert bool(binding.references) == select
        for reference in binding.references:
            selected = definitions[reference]
            assert selected.instructions in material_call[0].instructions
            assert selected.instruction_purpose == ("evaluator" if binding.evaluator else "actor")
        if binding.evaluator:
            actor = session.bindings[0]
            assert actor.task_scope != binding.task_scope
            for reference in actor.references:
                assert definitions[reference].instructions not in material_call[0].instructions
