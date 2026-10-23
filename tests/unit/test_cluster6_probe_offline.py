"""Offline diagnosis with real request builders and synthetic data, never a provider.

These checks cannot explain a previous model's DENY or establish semantic quality.
No DEV records, environment credentials, external network or real ledger are read.
"""

import asyncio
import json
import runpy
from pathlib import Path
from types import SimpleNamespace

import pytest

from pib.adapters.model.local_knowledge_privacy import LocalKnowledgePrivacy
from pib.agents.conversation.semantic import propose, review_answer
from pib.agents.research.agent import ResearchAgent, ResearchReviewer
from pib.agents.research.models import ResearchInput
from pib.bootstrap.conversation_limits import ConversationOperatingLimits
from pib.core.conversation import (
    AnswerReviewInput,
    ConversationProposal,
    FocusedInvestigationScope,
)
from pib.core.errors import PortError
from pib.core.research_review import validate_publication_review, validate_research_proposal
from pib.identity.models import Principal
from pib.model.models import ModelResponse, ModelUsage
from pib.model.schema import structured_schema
from tests.unit.test_conversation import context_fixture, outcome_fixture
from tests.unit.test_research_review import proposal_fixture


class OfflineModel:
    """No SDK, network, credentials, automatic repair or retries."""

    def __init__(self, output):
        self.output = output
        self.calls = []

    async def generate(self, request, output_type):
        self.calls.append((request, output_type))
        output = output_type.model_validate(self.output)
        return ModelResponse(
            output=output.model_dump(mode="json"),
            provider="offline-fixture",
            model="offline-fixture",
            usage=ModelUsage(),
        )


async def no_fence_mutation():
    pass


async def downstream_requests():
    """Render actual privacy/understanding/review/research wire requests offline."""
    _, context = context_fixture()
    owner = Principal(user_id="offline-owner")
    privacy_model = OfflineModel({"decision": "PERMIT", "minimized_excerpt": ""})
    assert await LocalKnowledgePrivacy(privacy_model).permit_task_output(
        owner, context.model_dump_json()
    )
    understanding = OfflineModel(
        {
            "context_fingerprint": context.manifest.digest,
            "outcomes": [outcome_fixture().model_dump(mode="json")],
            "handoffs": [],
        }
    )
    proposal = await propose(
        understanding,
        "What do these historical results establish?",
        context,
        operation_ref="offline:understand",
        revalidate=no_fence_mutation,
        max_output_tokens=2048,
    )
    review_context = context.model_copy(
        update={"manifest": context.manifest.model_copy(update={"purpose": "ANSWER_REVIEW"})}
    )
    target = AnswerReviewInput(
        original_question="What do these historical results establish?",
        manifest=review_context.manifest,
        outcome=proposal.outcomes[0],
        receipt_fingerprints=(),
    )
    answer_critic = OfflineModel(
        {
            "input_fingerprint": target.digest,
            "verdict": "ACCEPT",
            "objections": [],
            "required_qualifications": [],
        }
    )
    answer_review = await review_answer(
        answer_critic,
        target,
        review_context,
        operation_ref="offline:review",
        revalidate=no_fence_mutation,
        max_output_tokens=2048,
    )
    assert target.accepted(answer_review)
    intent, publication, observations = proposal_fixture()
    link = publication.outcome.intent
    scope = FocusedInvestigationScope(
        child_ref=publication.outcome.run_ref,
        thread_ref="offline:thread",
        turn_ref="offline:turn",
        fence=context.manifest.fence.model_copy(
            update={"parent_intent": link, "current_intent": link}
        ),
        original_expression="Investigate the historical measurement.",
        exact_question="What was measured in this inspected sample?",
        objective="Assess the exact historical sample measurement.",
        time_scope="HISTORICAL",
        as_of=publication.outcome.evaluated_at,
        inherited_constraints=tuple(
            r.model_dump_json()
            for r in (
                *intent.semantic_payload.requirements,
                *intent.semantic_payload.source_requirements,
            )
        ),
        permitted_differences=("Exact historical child question",),
        interpretation_basis_refs=("offline:turn",),
        authorization_mode="EXPLICIT_HISTORICAL_BRIEF",
        context_fingerprint=context.manifest.digest,
    )
    research_input = ResearchInput(
        focused_scope=scope,
        intent=intent,
        run_ref=publication.outcome.run_ref,
        discovery_available=False,
        observations=observations,
        remaining_actions=0,
        observed_at=publication.outcome.evaluated_at,
    )
    decision_model = OfflineModel(
        {"action": "finish", "skill": "synthesis", "summary": "Retained evidence only"}
    )
    await ResearchAgent(model=decision_model, max_output_tokens=2048).decide(
        research_input, operation_ref="offline:decide"
    )
    researcher = OfflineModel(publication.model_dump(mode="json"))
    child = await ResearchAgent(model=researcher, max_output_tokens=2048).propose(
        research_input, operation_ref="offline:research"
    )
    critic = OfflineModel({"verdict": "ACCEPT", "summary": "Fixture only"})
    research_review = await ResearchReviewer(model=critic, max_output_tokens=2048).review(
        intent,
        child,
        observations,
        operation_ref="offline:research-review",
        assessed_at=publication.outcome.evaluated_at,
        focused_scope=scope,
    )
    assert (
        validate_publication_review(
            intent, child, observations, research_review, focused_scope=scope
        )
        == "SUPPORTED"
    )
    return [
        *privacy_model.calls,
        *understanding.calls,
        *answer_critic.calls,
        *decision_model.calls,
        *researcher.calls,
        *critic.calls,
    ]


def request_sizes():
    return [
        {
            "schema": output_type.__name__,
            "prompt_version": request.prompt_version,
            "full_input_bytes": len(request.instructions.encode())
            + len(request.input_json.encode())
            + len(json.dumps(structured_schema(output_type)).encode())
            + 1024,
            "max_output_tokens": request.max_output_tokens,
            "fixture_output_tokens": "NOT MEASURED; no tokenizer/model used",
        }
        for request, output_type in asyncio.run(downstream_requests())
    ]


def test_real_request_builders_and_independent_targets_fit_small_synthetic_case():
    sizes = request_sizes()
    # Zero remaining investigation actions now finish without a decision model call.
    assert len(sizes) == 5
    assert all(item["full_input_bytes"] <= 48_000 for item in sizes)
    assert all(item["max_output_tokens"] <= 2048 for item in sizes)


def test_owner_pause_rejects_old_probe_before_credentials_database_or_provider(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("PIB_POSTGRES_DSN", raising=False)
    probe = runpy.run_path(
        str(Path(__file__).resolve().parents[2] / "scripts" / "cluster6_model_probe.py")
    )
    # No other args or credentials exist: reaching any normal preflight or model
    # setup would fail this assertion rather than silently exercise external I/O.
    with pytest.raises(ValueError, match="Paid execution paused"):
        asyncio.run(probe["run"](SimpleNamespace(execute=True)))


@pytest.mark.parametrize("deny_action", [None, "pii.context.read", "pii.research.execute"])
def test_initial_platform_authorization_precedes_all_protected_parent_reads(deny_action):
    probe = runpy.run_path(
        str(Path(__file__).resolve().parents[2] / "scripts" / "cluster6_model_probe.py")
    )
    events = []
    intent, publication, _ = proposal_fixture()
    owner = Principal(user_id="offline-owner")
    brief = SimpleNamespace(intent=publication.outcome.intent)
    record = SimpleNamespace(start=SimpleNamespace(input={"conversation_id": "offline:formation"}))

    class IAM:
        async def authorize(self, request):
            events.append(request.action)
            return SimpleNamespace(allowed=request.action != deny_action)

    class Briefs:
        async def get(self, principal, tracking_ref, brief_ref):
            events.append("brief")
            return brief

    class Tracking:
        async def get(self, principal, tracking_ref):
            events.append("tracking")
            return record

    class Canonical:
        async def get_version(self, principal, conversation_id, version):
            events.append("canonical")
            return intent

    async def exercise():
        command = probe["load_parent"](
            owner, "offline:tracking", "offline:brief", IAM(), Briefs(), Tracking(), Canonical()
        )
        if deny_action:
            with pytest.raises(ValueError, match="DEV IAM denied"):
                await command
            assert not {"brief", "tracking", "canonical"} & set(events)
        else:
            assert await command == (brief, record, intent)
            assert events == [
                "pii.context.read",
                "pii.research.execute",
                "brief",
                "tracking",
                "canonical",
            ]

    asyncio.run(exercise())


def test_published_observation_snapshot_cannot_stand_in_for_inspected_passage():
    intent, publication, observations = proposal_fixture()
    validate_research_proposal(intent, publication, observations)
    # Mirrors the documented final-brief snapshot: identity/digest retained,
    # original acquired excerpt deliberately absent. Never synthesize it from
    # an earlier AI answer or supporting assessment.
    snapshots = tuple(item.model_copy(update={"excerpt": None}) for item in observations)
    with pytest.raises(ValueError, match="assessment excerpt absent from source observation"):
        validate_research_proposal(intent, publication, snapshots)


def test_valid_generic_plural_response_exceeds_the_specific_one_outcome_profile():
    _, context = context_fixture()
    outcomes = tuple(
        outcome_fixture().model_copy(update={"outcome_ref": f"answer:{i}"}) for i in range(2)
    )
    proposal = ConversationProposal(
        context_fingerprint=context.manifest.digest,
        outcomes=outcomes,
        handoffs=(),
    )
    proposal.validate_context(context.manifest)
    response = ModelResponse(
        output=proposal.model_dump(mode="json"),
        provider="offline-fixture",
        model="offline-fixture",
        usage=ModelUsage(),
    )
    # Demonstrates the compatibility risk without trimming or exempting an outcome.
    with pytest.raises(PortError, match="CONVERSATION_OPERATING_LIMIT"):
        ConversationOperatingLimits(max_outcomes=1).check_output(response, ConversationProposal)


@pytest.mark.parametrize("decision", ["PERMIT", "DENY"])
def test_task_privacy_outcome_is_not_changed_by_account_metadata_hypothesis(decision):
    """A synthetic decision proves enforcement, not the classifier's correctness."""

    async def exercise():
        model = OfflineModel({"decision": decision, "minimized_excerpt": ""})
        policy = LocalKnowledgePrivacy(model)
        intent, _, _ = proposal_fixture()
        result = await policy.permit_task_output(
            Principal(user_id="offline-owner"), intent.model_dump_json()
        )
        assert result is (decision == "PERMIT")
        assert len(model.calls) == 1
        assert json.loads(model.calls[0][0].input_json)["text"] == intent.model_dump_json()

    asyncio.run(exercise())


@pytest.mark.parametrize(
    "text", ["x" * 64001, "password=offline-secret-fixture"], ids=["oversize", "secret"]
)
def test_deterministic_privacy_denial_occurs_without_model_dispatch(text):
    async def exercise():
        model = OfflineModel({"decision": "PERMIT", "minimized_excerpt": ""})
        assert not await LocalKnowledgePrivacy(model).permit_task_output(
            Principal(user_id="offline-owner"), text
        )
        assert not model.calls

    asyncio.run(exercise())


def test_review_veto_preserves_exact_question_answer_and_counterevidence():
    async def exercise():
        _, context = context_fixture()
        context = context.model_copy(
            update={"manifest": context.manifest.model_copy(update={"purpose": "ANSWER_REVIEW"})}
        )
        target = AnswerReviewInput(
            original_question="What do these results establish?",
            manifest=context.manifest,
            outcome=outcome_fixture(),
            receipt_fingerprints=(),
        )
        critic = OfflineModel(
            {
                "input_fingerprint": target.digest,
                "verdict": "ACCEPT",
                "objections": [
                    {
                        "severity": "MATERIAL",
                        "explanation": "Fixture veto",
                        "basis_refs": ["opposing"],
                    }
                ],
                "required_qualifications": [],
            }
        )
        result = await review_answer(
            critic,
            target,
            context,
            operation_ref="offline:veto",
            revalidate=no_fence_mutation,
            max_output_tokens=2048,
        )
        assert not target.accepted(result)
        sent = json.loads(critic.calls[0][0].input_json)
        assert sent["target"]["outcome"]["text"] == target.outcome.text
        assert sent["authorized_context"]["content"]["opposing"] == context.content["opposing"]

    asyncio.run(exercise())


if __name__ == "__main__":
    print(
        json.dumps(
            {"evidence": "SYNTHETIC_REQUEST_BUILDERS_ONLY", "requests": request_sizes()}, indent=2
        )
    )
