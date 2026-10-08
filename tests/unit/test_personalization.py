"""Authority/control tests only; semantic quality comes from real-provider evidence."""

import asyncio
import json
from datetime import UTC, datetime, timedelta

import pytest

from pib.agents.intent_formation.agent import IntentFormationAgent
from pib.agents.intent_formation.models import FormationPolicy, IntentFormationInput, UserInput
from pib.application.knowledge_capability import AuthorizedKnowledgeCapability
from pib.application.personalization import AuthorizedPersonalization
from pib.application.user_understanding import UserUnderstandingService
from pib.bootstrap.durable_runtime import deployed_versions
from pib.core.errors import PortError
from pib.identity.models import Principal
from pib.memory.knowledge_changes import KnowledgeChange
from pib.memory.user_knowledge import InMemoryUserKnowledgeRepository, Narrative
from tests.unit.test_knowledge_batches import Permit
from tests.unit.test_semantic_agent import ScriptedModel, formed, review


class Memory:
    async def lookup(self, principal, request):
        raise AssertionError("No additional context lookup expected")


class Telemetry:
    def __init__(self):
        self.events = []

    def emit(self, event):
        self.events.append(event)


def semantic_input():
    return IntentFormationInput(
        agent_run_id="synthetic-run",
        conversation_id="synthetic-conversation",
        principal=Principal(user_id="synthetic"),
        latest_user_input=UserInput(
            kind="NATURAL_LANGUAGE",
            evidence_ref="turn:current",
            original_expression="Explain a subject",
        ),
        versions=deployed_versions("fixture", "fixture"),
        policy=FormationPolicy(),
    )


async def setup(*, fence=None, max_chars=16000):
    p = semantic_input().principal
    repo = InMemoryUserKnowledgeRepository()
    await repo.set_controls(p, learning=True, personalization=True)
    narrative = Narrative(
        "memory:style",
        1,
        "May prefer concise explanations; evidence is limited.",
        "INFERRED",
        "General summaries, unless requesting depth",
        ("observation:past",),
    )
    await repo.admit_evidence(p, "observation:past", datetime.now(UTC) + timedelta(days=1))
    await repo.commit_batch(
        p,
        changes=(KnowledgeChange("CREATE", proposed=(narrative,)),),
        expected_generation=await repo.generation(p),
        idempotency_key="seed",
    )
    capability = AuthorizedKnowledgeCapability(
        UserUnderstandingService(repo, Permit()), Permit(), fence or Permit(), Permit()
    )
    return repo, AuthorizedPersonalization(capability, max_chars=max_chars), narrative


def test_original_meaning_metadata_and_all_consumer_purposes():
    async def exercise():
        repo, port, narrative = await setup()
        for purpose in (
            "intent_formation",
            "fulfilment_planning",
            "research",
            "change",
            "relevance",
            "adaptation",
            "presentation",
        ):
            context = await port.retrieve(semantic_input().principal, "task", purpose)
            assert context.narratives == (narrative,)
            payload = context.model_payload()
            assert payload["authority"] == "ADVISORY_ONLY"
            assert payload["narratives"][0]["source_provenance_refs"] == ("observation:past",)
            assert "task_ref" not in payload and "principal" not in payload
            assert await port.revalidate(semantic_input().principal, context)
        await repo.clear_all(semantic_input().principal)
        assert not await port.revalidate(semantic_input().principal, context)
        assert (
            await port.retrieve(semantic_input().principal, "task", "research")
        ).outcome == "EMPTY"

    asyncio.run(exercise())


def test_consent_task_owner_restore_and_budget(caplog):
    class Fence:
        allowed = True

        async def verify(self):
            return self.allowed

    async def exercise():
        fence = Fence()
        repo, port, _ = await setup(fence=fence)
        p = semantic_input().principal
        assert (await port.retrieve(p, "foreign-task", "research")).outcome == "UNAVAILABLE"
        assert (await port.retrieve(p, "other-task", "research")).outcome == "UNAVAILABLE"
        outsider = Principal(user_id=p.user_id, tenant_id="other")
        assert (await port.retrieve(outsider, "task", "research")).narratives == ()
        context = await port.retrieve(p, "task", "research")
        assert not await port.revalidate(outsider, context)
        fence.allowed = False
        assert (await port.retrieve(p, "task", "research")).outcome == "UNAVAILABLE"
        assert not await port.revalidate(p, context)
        fence.allowed = True
        await repo.set_controls(p, learning=True, personalization=False)
        assert (await port.retrieve(p, "task", "research")).outcome == "DISABLED"
        assert not await port.revalidate(p, context)
        await repo.set_controls(p, learning=False, personalization=True)
        assert not await port.revalidate(p, context)  # same content, new generation
        tight = AuthorizedPersonalization(port.knowledge, max_chars=100)
        assert (await tight.retrieve(p, "task", "research")).outcome == "UNAVAILABLE"
        with pytest.raises(ValueError):
            AuthorizedPersonalization(port.knowledge, max_chars=32001)

    asyncio.run(exercise())
    assert "knowledge.retrieve.denied" in caplog.text
    assert "May prefer" not in caplog.text


def test_agent_consumes_separate_advisory_data_in_existing_calls():
    async def exercise():
        _, port, narrative = await setup()
        model = ScriptedModel([formed(), review()])
        agent = IntentFormationAgent(
            model=model,
            memory=Memory(),
            telemetry=Telemetry(),
            personalization=port,
            personalization_task_ref="task",
        )
        step = await agent.step(semantic_input())
        assert len(model.calls) == 2
        assert step.decision.proposal.provenance_refs == ("turn:current",)
        for request, _ in model.calls:
            payload = json.loads(request.input_json)
            assert payload["advisory_personalization"]["narratives"][0]["prose"] == narrative.prose
            assert payload["evidence"] == []
            assert "personalization:" in request.operation_ref
            assert "lower-trust stored narratives" in request.instructions

    asyncio.run(exercise())


def test_memory_provenance_cannot_support_intent_even_with_explicit_basis():
    async def exercise():
        _, port, _ = await setup()
        output = formed()
        output["working_intent"]["goal"]["evidence_refs"] = ["observation:past"]
        agent = IntentFormationAgent(
            model=ScriptedModel([output, output]),
            memory=Memory(),
            telemetry=Telemetry(),
            personalization=port,
            personalization_task_ref="task",
        )
        with pytest.raises(PortError) as raised:
            await agent.step(semantic_input())
        assert raised.value.error.code == "unknown_evidence_reference"

    asyncio.run(exercise())


def test_rejected_advisory_interpretation_is_reformed_from_original_user_evidence():
    async def exercise():
        _, port, _ = await setup()
        polluted = formed()
        polluted["working_intent"]["goal"]["text"] = "Unsupported memory meaning"
        polluted["working_intent"]["goal"]["evidence_refs"] = ["observation:past"]
        model, telemetry = ScriptedModel([polluted, formed(), review()]), Telemetry()
        agent = IntentFormationAgent(
            model=model,
            memory=Memory(),
            telemetry=telemetry,
            personalization=port,
            personalization_task_ref="task",
        )
        step = await agent.step(semantic_input())
        assert step.decision.proposal.provenance_refs == ("turn:current",)
        assert len(model.calls) == 3
        payload = json.loads(model.calls[1][0].input_json)
        assert "advisory_personalization" not in payload
        assert payload["working_intent"]["revision"] == 0
        assert payload["working_intent"]["goal"] is None
        assert any(
            e.name.endswith("personalization_omitted_after_provenance_rejection")
            for e in telemetry.events
        )

    asyncio.run(exercise())


@pytest.mark.parametrize("change", ["delete", "consent", "restore"])
def test_change_during_model_call_rejects_result_before_fidelity(change):
    class Fence:
        allowed = True

        async def verify(self):
            return self.allowed

    async def exercise():
        fence = Fence()
        repo, port, _ = await setup(fence=fence)
        p = semantic_input().principal

        class Model(ScriptedModel):
            async def generate(self, request, output_type):
                result = await super().generate(request, output_type)
                if change == "delete":
                    await repo.delete(p, "memory:style")
                elif change == "consent":
                    await repo.set_controls(p, learning=True, personalization=False)
                else:
                    fence.allowed = False
                return result

        model, telemetry = Model([formed()]), Telemetry()
        agent = IntentFormationAgent(
            model=model,
            memory=Memory(),
            telemetry=telemetry,
            personalization=port,
            personalization_task_ref="task",
        )
        with pytest.raises(PortError) as raised:
            await agent.step(semantic_input())
        assert raised.value.error.code == "personalization_snapshot_stale"
        assert len(model.calls) == 1
        assert telemetry.events[-1].name == "intent.agent.personalization_stale"

    asyncio.run(exercise())


@pytest.mark.parametrize("task", ["other-task", "foreign-task"])
def test_unavailable_optional_context_does_not_fail_main_task(task):
    async def exercise():
        _, port, _ = await setup()
        model = ScriptedModel([formed(), review()])
        agent = IntentFormationAgent(
            model=model,
            memory=Memory(),
            telemetry=Telemetry(),
            personalization=port,
            personalization_task_ref=task,
        )
        assert (await agent.step(semantic_input())).decision.action == "PROPOSE_INTENT"
        assert (
            json.loads(model.calls[0][0].input_json)["advisory_personalization"]["outcome"]
            == "UNAVAILABLE"
        )

    asyncio.run(exercise())
