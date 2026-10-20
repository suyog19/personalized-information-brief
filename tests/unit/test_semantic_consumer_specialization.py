"""Consumer scope wiring; recording sessions are not semantic-quality evidence.

Shared consumption/lifecycle tests and durable journeys establish the wrapper's
selection and attribution behavior. These checks isolate role separation at the
actual semantic callers while retaining their existing output/veto contracts.
"""

import json
from pathlib import Path

from pib.agents.brief_composer import BriefComposer
from pib.agents.intent_formation.agent import IntentFormationAgent
from pib.agents.research.attention import assess_attention
from pib.agents.research.fulfilment import assess_fulfilment
from pib.bootstrap.settings import Settings
from pib.evaluation.corpus import load_corpus
from pib.evaluation.dev_adapters import DevelopmentMemory, DevelopmentTelemetry
from pib.evaluation.semantic_smoke import scenario_input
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
