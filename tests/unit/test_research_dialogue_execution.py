"""Original-dialogue execution/fencing tests with controlled ports, no paid calls."""

import json
from datetime import UTC, datetime

import pytest

from pib.agents.research.models import ResearchDecision, WorldResearchSynthesis
from pib.application.orchestration.service import ApplicationOrchestrator
from pib.application.workbench import ConversationHistory, ConversationTurn
from pib.bootstrap import research_execution as module
from pib.bootstrap.durable_runtime import deployed_versions
from pib.bootstrap.research_execution import ResearchBudgetOperations, ResearchExecution
from pib.core.errors import PortError
from pib.model.models import ModelResponse, ModelUsage
from pib.persistence.research import ResearchAdmission, ResearchPublication
from pib.persistence.research_execution import ResearchLaunch
from pib.runtime.models import ResourceUsage, RunSnapshot
from pib.runtime.policy import fingerprint
from pib.runtime.records import AgentRunRecord, RuntimeOperationRecord
from pib.tools.discovery import DiscoveryCapability
from tests.integration.test_integrated_research_storage import program
from tests.presentation_support import OWNER, run
from tests.unit.test_research_product_service import Authorization, Tracking
from tests.unit.test_research_review import proposal_fixture


class History:
    def __init__(self):
        self.value = ConversationHistory(
            status="PARTIAL",
            turns=(
                ConversationTurn(
                    role="user",
                    text="Original expression — unchanged  spacing",
                    evidence_ref="original:1",
                ),
                ConversationTurn(
                    role="assistant", text="Original clarification?", evidence_ref="original:2"
                ),
                ConversationTurn(
                    role="user", text="Exact original reply", evidence_ref="original:3"
                ),
            ),
            limitations=("Historical timestamps are unavailable",),
        )

    async def read(self, record):
        return self.value


class Sessions:
    def __init__(self, launch, observations):
        self.value, self.sources = launch, observations
        self.finished = None
        self.events = []

    async def launch(self, principal, ref):
        return self.value

    async def program_ready(self, approved):
        return True

    async def completion(self, principal, ref):
        return self.finished

    async def observations(self, principal, ref):
        return self.sources

    async def event(self, principal, ref, event):
        self.events.append(event)
        return event

    async def recorded_event(self, principal, run_ref, event_ref):
        return next((event for event in self.events if event.event_ref == event_ref), None)

    async def finish(self, principal, ref, intent, completion):
        self.finished = completion


class Artifacts:
    async def require_live(self, principal, run_ref, runtime_ref):
        return None


def fixture_discovery_catalog():
    return (
        DiscoveryCapability(
            capability_ref="exa.metadata.v0.1",
            provider_ref="fixture-exa",
            tool_name="research.search",
            argument_contract="metadata-query-v0.1",
            description="Controlled metadata discovery fixture, not live Exa",
            max_results=10,
            max_cost_usd=0.007,
            rights_ref="synthetic-discovery",
            execution_kind="CONTROLLED_SIMULATION",
        ),
    )


class Tools:
    def discovery_catalog(self):
        return fixture_discovery_catalog() if self.catalog()[0] else ()

    def catalog(self):
        return True, ()

    async def revalidate_evidence(self, principal, run_ref):
        return None


class Canonical:
    def __init__(self, intent):
        self.intent = intent

    async def get_version(self, principal, conversation_id, version):
        return self.intent


class Model:
    def __init__(self, proposal):
        self.proposal = proposal
        self.calls = []
        self.after_call = lambda: None

    async def generate(self, request, output_type):
        self.calls.append(request)
        payload = json.loads(request.input_json)
        if issubclass(output_type, ResearchDecision):
            output = {"action": "finish", "skill": "synthesis", "summary": "Stop with evidence"}
        elif output_type in {ResearchPublication, WorldResearchSynthesis}:
            output = self.proposal.model_dump(mode="json")
            output["outcome"]["evaluated_at"] = payload["observed_at"]
            output["briefing"]["observed_through"] = payload["observed_at"]
            if output_type is WorldResearchSynthesis and output.get("world_knowledge"):
                output["world_knowledge"] = {"updates": output["world_knowledge"]["updates"]}
        else:
            output = {"verdict": "ACCEPT", "summary": "Scripted review, no semantic claim"}
        self.after_call()
        return ModelResponse(
            output=output, provider="scripted", model="fixture", usage=ModelUsage()
        )


def fixture(monkeypatch):
    intent, proposal, observations = proposal_fixture()
    versions = deployed_versions("fixture", "fixture")
    record = ApplicationOrchestrator(None, versions).create_record(OWNER, "Original request")
    record = record.model_copy(
        update={
            "state": "saved",
            "canonical_ref": intent.canonical_ref,
            "canonical_version": intent.version,
            "start": record.start.model_copy(
                update={"input": {"conversation_id": intent.conversation_id}}
            ),
        }
    )
    admission = ResearchAdmission(
        run_ref=proposal.outcome.run_ref,
        tracking_ref=record.id,
        intent=proposal.outcome.intent,
        expected_edit_token=record.edit_token,
        runtime_run_ref=record.start.agent_run_id,
        idempotency_key="fixture-start",
    )
    approved = program()
    launch = ResearchLaunch(
        admission=admission,
        start=record.start.model_copy(
            update={
                "input": {"conversation_id": intent.conversation_id, "run_ref": admission.run_ref},
                "limits": approved.limits,
            }
        ),
        program=approved,
    )
    history, authorization, model = History(), Authorization(), Model(proposal)
    sessions = Sessions(launch, observations)
    execution = ResearchExecution(
        model=model,
        operations=None,
        sessions=sessions,
        artifacts=Artifacts(),
        canonical=Canonical(intent),
        authorization=authorization,
        tools=Tools(),
        telemetry=None,
        tracking=Tracking(record),
        history=history,
    )
    # Durable operation recovery is covered by actual Runtime/PostgreSQL tests;
    # retain the production pre/post-call context and source guards here.
    monkeypatch.setattr(module, "DurableModelGateway", lambda **kwargs: kwargs["provider"])
    return execution, launch, history, authorization, model, sessions, observations


async def runtime_record(execution, launch, observations):
    intake = await execution.prepare_start(launch.start)
    working = {
        **intake.working_state,
        "observation_refs": [observation.observation_ref for observation in observations],
    }
    now = datetime.now(UTC)
    return AgentRunRecord(
        snapshot=RunSnapshot(
            agent_run_id=launch.start.agent_run_id,
            status="RUNNING",
            revision=0,
            versions=launch.start.versions,
            usage=ResourceUsage(),
        ),
        principal=OWNER,
        conversation_id=intake.conversation_id,
        agent_definition=launch.start.agent_definition,
        limits=launch.start.limits,
        working_state=working,
        created_at=now,
        updated_at=now,
    )


def test_command_evidence_keeps_canonical_identity_out_of_prose_without_changing_launch(
    monkeypatch,
):
    from pib.memory.technical_privacy import contains_obvious_secret_or_payment_data

    async def exercise():
        execution, launch, history, _, model, sessions, _ = fixture(monkeypatch)
        canonical_ref = "canonical:" + "abcdef" + "4111111111111111" + "abcdefabcd"
        launch = launch.model_copy(
            update={
                "admission": launch.admission.model_copy(
                    update={
                        "intent": launch.admission.intent.model_copy(
                            update={"canonical_ref": canonical_ref}
                        )
                    }
                )
            }
        )
        sessions.value = launch
        before = launch.model_dump(mode="json")
        original_turns = history.value.model_dump(mode="json")
        intake = await execution.prepare_start(launch.start)
        assert contains_obvious_secret_or_payment_data(canonical_ref)
        assert not contains_obvious_secret_or_payment_data(intake.evidence.original_expression)
        assert canonical_ref not in intake.evidence.original_expression
        assert intake.evidence.evidence_ref == "research-command:" + launch.admission.run_ref
        assert sessions.value.model_dump(mode="json") == before
        assert history.value.model_dump(mode="json") == original_turns
        assert not model.calls

    run(exercise())


def test_original_dialogue_reaches_researcher_and_independent_reviewer_from_trusted_port(
    monkeypatch,
):
    async def exercise():
        execution, launch, history, _, model, sessions, observations = fixture(monkeypatch)
        record = await runtime_record(execution, launch, observations)
        assert "original_dialogue" not in record.working_state
        assert record.working_state["dialogue_refs"] == [
            turn.evidence_ref for turn in history.value.turns
        ]
        result = await execution.step(record)
        assert result.result_ref and sessions.finished
        assert len(model.calls) == 3
        expected = [
            turn.model_dump(mode="json", exclude={"recorded_at"}) for turn in history.value.turns
        ]
        for request in model.calls:
            payload = json.loads(request.input_json)
            assert payload["original_dialogue"] == expected
            assert payload["dialogue_status"] == "PARTIAL"
            assert payload["dialogue_limitations"] == list(history.value.limitations)
        assert record.working_state["dialogue_fingerprint"] == fingerprint(expected)

    run(exercise())


@pytest.mark.parametrize("mutation", ["expired", "changed", "context_denied"])
def test_required_dialogue_expiry_change_or_context_revocation_blocks_model_dispatch(
    monkeypatch, mutation
):
    async def exercise():
        execution, launch, history, authorization, model, sessions, observations = fixture(
            monkeypatch
        )
        record = await runtime_record(execution, launch, observations)
        if mutation == "expired":
            history.value = ConversationHistory(status="UNAVAILABLE", limitations=("Expired",))
        elif mutation == "changed":
            history.value = history.value.model_copy(
                update={
                    "turns": (
                        history.value.turns[0].model_copy(
                            update={"text": "Changed original expression"}
                        ),
                    )
                }
            )
        else:
            authorization.denied.add("pii.context.read")
        with pytest.raises(PortError):
            await execution.step(record)
        assert not model.calls and not sessions.finished

    run(exercise())


def test_completed_operation_usage_event_recovers_without_new_charge_identity(monkeypatch):
    class Repository:
        completed = None
        finish_calls = 0

        async def begin_operation(self, principal, operation):
            return self.completed or operation

        async def finish_operation(self, principal, operation, usage_delta):
            self.finish_calls += 1
            self.completed = operation.model_copy(update={"usage": usage_delta})

    class Gate:
        async def check(self):
            return None

    class BudgetSessions(Sessions):
        fail_event = True

        def __init__(self, launch):
            super().__init__(launch, ())
            self.reservations, self.settlements, self.usage_events = {}, {}, {}

        async def reserve(self, principal, launch, operation_ref, amount, request_fingerprint):
            prior = self.reservations.setdefault(operation_ref, (amount, request_fingerprint))
            assert prior == (amount, request_fingerprint)

        async def settle(self, principal, launch, operation_ref, amount):
            prior = self.settlements.setdefault(operation_ref, amount)
            assert prior == amount

        async def event(self, principal, run_ref, event):
            if self.fail_event:
                self.fail_event = False
                raise ValueError("injected crash before usage event persistence")
            prior = self.usage_events.setdefault(event.event_ref, event)
            assert prior.data == event.data
            return prior

    async def exercise():
        _, launch, _, _, _, _, _ = fixture(monkeypatch)
        sessions, repository = BudgetSessions(launch), Repository()
        adapter = ResearchBudgetOperations(repository, sessions, launch, Gate())
        operation = RuntimeOperationRecord(
            agent_run_id=launch.start.agent_run_id,
            operation_ref="model:original-operation",
            kind="MODEL",
            request_fingerprint="immutable-request",
            status="STARTED",
            attribution={
                "cost_reservation": 0.1,
                "provider": "fixture",
                "model": "fixture",
                "prompt_version": "fixture-prompt",
                "schema_version": "fixture-schema",
            },
        )
        await adapter.begin_operation(OWNER, operation)
        succeeded = RuntimeOperationRecord.model_validate(
            {**operation.model_dump(), "status": "SUCCEEDED", "result": {"answer": "fixture"}}
        )
        usage = {"input_tokens": 11, "output_tokens": 7, "cost_usd": 0.03, "latency_ms": 20}
        with pytest.raises(ValueError, match="injected crash"):
            await adapter.finish_operation(OWNER, succeeded, usage)
        replay = await adapter.begin_operation(OWNER, operation)
        assert replay.status == "SUCCEEDED"
        await adapter.begin_operation(OWNER, operation)
        assert repository.finish_calls == 1
        assert (
            len(sessions.reservations)
            == len(sessions.settlements)
            == len(sessions.usage_events)
            == 1
        )
        event = sessions.usage_events[operation.operation_ref + ":usage"]
        assert event.data["usage"] == usage
        assert event.data["operation_ref"] == operation.operation_ref
        assert event.data["cost_reservation_usd"] == 0.1

    run(exercise())


def test_dialogue_revocation_during_call_blocks_further_calls_and_publication(monkeypatch):
    async def exercise():
        execution, launch, _, authorization, model, sessions, observations = fixture(monkeypatch)
        record = await runtime_record(execution, launch, observations)
        model.after_call = lambda: authorization.denied.add("pii.context.read")
        with pytest.raises(PortError, match="RESEARCH_CONTEXT_DENIED"):
            await execution.step(record)
        assert len(model.calls) == 1 and not sessions.finished

    run(exercise())
