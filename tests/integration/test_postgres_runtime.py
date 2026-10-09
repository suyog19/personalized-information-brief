"""Real PostgreSQL transaction tests. No semantic-quality or Dapr claims."""

import asyncio
import os
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import pytest
from psycopg.types.json import Jsonb

from pib.adapters.postgres.canonical_intents import PostgresCanonicalIntentRepository
from pib.adapters.postgres.database import Database, owner_scope
from pib.adapters.postgres.evidence import (
    PostgresConversationRepository,
    PostgresEvidenceMetadata,
)
from pib.adapters.postgres.runtime import PostgresRuntimeRepository
from pib.agents.intent_formation.prompt_assets import AGENT_VERSION, PROMPT_VERSION, SCHEMA_VERSION
from pib.core.canonicalization import (
    AcceptedIntent,
    CanonicalCommit,
    Committer,
    FormationAttribution,
)
from pib.core.errors import ErrorCategory, PortError
from pib.core.types import VersionEnvelope
from pib.identity.models import Principal
from pib.persistence.models import ConversationEvidence, EvidenceKind
from pib.runtime.models import (
    CancelRequest,
    HumanInputRequest,
    HumanInputResponse,
    ResourceLimits,
    ResumeRequest,
    RunSnapshot,
    RunStatus,
    StartRequest,
)
from pib.runtime.records import (
    AgentRunRecord,
    OperationKind,
    OperationStatus,
    RuntimeOperationRecord,
)

DSN = os.environ.get("PIB_TEST_POSTGRES_DSN")
pytestmark = pytest.mark.skipif(not DSN, reason="PIB_TEST_POSTGRES_DSN is required")


def run(coroutine):
    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
        return runner.run(coroutine)


@pytest.fixture
def database():
    database = Database(DSN)
    run(database.migrate_all(Path("migrations")))
    return database


@pytest.fixture
def principal():
    return Principal(user_id="user:" + uuid4().hex, tenant_id="tenant:1")


@pytest.mark.parametrize("kind", ["PERSONAL_STATE", "PRIOR_INTENT"])
def test_immutable_typed_context_and_metadata_isolation(database, principal, kind):
    from pib.adapters.postgres.memory import PostgresMemory
    from pib.memory.models import ContextEvidence, ContextRequest
    from pib.persistence.models import EvidenceMetadata

    memory = PostgresMemory(database, "conversation:1")
    context = ContextEvidence(
        evidence_ref="context:1",
        kind=kind,
        original_expression="Trusted context expression",
        inferred=True,
        source_refs=("source:1",),
    )
    metadata = EvidenceMetadata(
        evidence_ref="context:1",
        owner_user_id=principal.user_id,
        tenant_id=principal.tenant_id,
        kind=EvidenceKind.INFERRED_CONTEXT,
        immutable=True,
        source_refs=("source:1",),
    )
    run(memory.append_context(principal, context, metadata))
    run(memory.append_context(principal, context, metadata))
    request = ContextRequest(
        kind=kind, semantic_need="subject", reason="Relevant context", candidate_refs=("context:1",)
    )
    assert run(memory.lookup(principal, request)).evidence == (context,)
    assert run(PostgresEvidenceMetadata(database).resolve(principal, "context:1")) == metadata
    foreign = Principal(user_id=principal.user_id, tenant_id="foreign")
    assert run(memory.lookup(foreign, request)).evidence == ()
    changed = context.model_copy(update={"original_expression": "Changed"})
    with pytest.raises(PortError):
        run(memory.append_context(principal, changed, metadata))


def versions():
    return VersionEnvelope(
        agent_definition=AGENT_VERSION,
        agent_contract="v0.1",
        prompt=PROMPT_VERSION,
        schema_version=SCHEMA_VERSION,
        semantic_policy="v0.1",
        model_provider="test",
        model="test",
        runtime="v0.1",
        runtime_configuration="test",
        capability_versions={"context": "v0.1", "canonicalize": "v0.1"},
    )


def evidence(conversation="conversation:1", ref="turn:1", expression="Original expression"):
    return ConversationEvidence(
        evidence_ref=ref,
        conversation_id=conversation,
        original_expression=expression,
        role="user",
    )


def command(principal, key="key:1", expected=None, text="Understand a subject"):
    return CanonicalCommit(
        accepted=AcceptedIntent(
            conversation_id="conversation:1",
            intent_semantics_version="v0.1",
            semantic_payload={
                "goal": {"text": text, "authority": "CURRENT_USER", "evidence_refs": ["turn:1"]},
            },
            provenance_refs=("turn:1",),
            formation_attribution=FormationAttribution(
                agent_definition_version=AGENT_VERSION,
                agent_contract_version="v0.1",
                prompt_version=PROMPT_VERSION,
                schema_version=SCHEMA_VERSION,
                semantic_policy_version="v0.1",
                proposal_revision=1,
                fidelity_reviewed_revision=1,
            ),
            committed_by=Committer(**principal.model_dump()),
            operation_ref=key,
            authorization_policy_version="test",
        ),
        expected_current_version=expected,
        idempotency_key=key,
        request_fingerprint=text + key,
    )


async def admitted(database, principal, limits=None):
    repository = PostgresRuntimeRepository(database, versions())
    request = StartRequest(
        agent_run_id="run:" + uuid4().hex,
        principal=principal,
        agent_definition="semantic-v0.4",
        idempotency_key="start:1",
        input={"text": "Hello"},
        versions=versions(),
        limits=limits or ResourceLimits(),
    )
    snapshot = await repository.create(request, "conversation:1", evidence(), {"input": "Hello"})
    return repository, request, snapshot


async def waiting(database, principal):
    repository, start, snapshot = await admitted(database, principal)
    record = await repository.get(principal, snapshot.agent_run_id)
    interaction = HumanInputRequest(
        interaction_ref="interaction:" + uuid4().hex,
        input_schema_version="v0.1",
        payload={"question": "Which subject?", "allow_skip": False},
    )
    next_snapshot = RunSnapshot.model_validate(
        {
            **snapshot.model_dump(),
            "status": RunStatus.WAITING_FOR_USER,
            "revision": 1,
            "pending_input": interaction,
            "usage": {"clarifications": 1},
        }
    )
    await repository.checkpoint(
        AgentRunRecord.model_validate(
            {
                **record.model_dump(),
                "snapshot": next_snapshot,
            }
        ),
        snapshot.revision,
        interaction,
    )
    response = ResumeRequest(
        agent_run_id=start.agent_run_id,
        principal=principal,
        expected_revision=1,
        expected_versions=versions(),
        idempotency_key="resume:1",
        response=HumanInputResponse(
            interaction_ref=interaction.interaction_ref,
            evidence_ref="turn:2",
            input_schema_version="v0.1",
            payload={"answer": "A subject"},
        ),
    )
    return repository, response


def test_canonical_receipt_replay_history_and_cas(database, principal):
    async def scenario():
        repository = PostgresCanonicalIntentRepository(database)
        first = await repository.commit_next(command(principal))
        second = await repository.commit_next(command(principal, "key:2", 1))
        replay = await PostgresCanonicalIntentRepository(Database(DSN)).commit_next(
            command(principal)
        )
        assert replay.replayed and replay.receipt == first.receipt
        assert second.receipt.version == 2
        assert (await repository.current(principal, "conversation:1")).version == 2
        assert (await repository.get_version(principal, "conversation:1", 1)).version == 1
        with pytest.raises(PortError, match="STALE_CANONICAL_VERSION"):
            await repository.commit_next(command(principal, "key:3", 1))
        with pytest.raises(PortError, match="IDEMPOTENCY_CONFLICT"):
            await repository.commit_next(command(principal, text="Changed meaning"))
        assert await repository.current(Principal(user_id="foreign"), "conversation:1") is None

    run(scenario())


@pytest.mark.parametrize("identical", [True, False])
def test_concurrent_canonical_commit(database, principal, identical):
    async def scenario():
        repository = PostgresCanonicalIntentRepository(database)
        outcomes = await asyncio.gather(
            *(
                repository.commit_next(command(principal, "key:1" if identical else f"key:{i}"))
                for i in range(8)
            ),
            return_exceptions=True,
        )
        successes = [value for value in outcomes if not isinstance(value, Exception)]
        assert len(successes) == (8 if identical else 1)
        assert all(value.receipt.version == 1 for value in successes)
        assert sum(not value.replayed for value in successes) == 1
        assert (await repository.current(principal, "conversation:1")).version == 1

    run(scenario())


def test_immutable_evidence_and_scope(database, principal):
    async def scenario():
        repository = PostgresConversationRepository(database)
        original = evidence()
        await repository.append(principal, original)
        await repository.append(principal, original)
        assert await repository.get(principal, "turn:1") == original
        assert await repository.get(Principal(user_id="foreign"), "turn:1") is None
        assert await repository.get(Principal(user_id=principal.user_id), "turn:1") is None
        with pytest.raises(PortError, match="EVIDENCE_IDEMPOTENCY_CONFLICT"):
            await repository.append(principal, evidence(expression="changed"))
        metadata = await PostgresEvidenceMetadata(database).resolve(principal, "turn:1")
        assert metadata.kind == EvidenceKind.USER_EXPRESSION and metadata.immutable
        with pytest.raises(PortError):
            async with database.transaction() as connection:
                await connection.execute(
                    "UPDATE pii.evidence SET body=%s WHERE owner_scope=%s",
                    (Jsonb({}), owner_scope(principal)),
                )
        assert await repository.get(principal, "turn:1") == original

    run(scenario())


def test_atomic_start_and_replay(database, principal):
    async def scenario():
        repository, request, snapshot = await admitted(database, principal)
        replay = await repository.create(request, "conversation:1", evidence(), {"input": "Hello"})
        assert replay == snapshot
        with pytest.raises(PortError, match="IDEMPOTENCY_CONFLICT"):
            await repository.create(
                request.model_copy(update={"input": {"text": "Changed"}}),
                "conversation:1",
                evidence(),
                {},
            )
        with pytest.raises(PortError, match="RUN_UNAVAILABLE"):
            await repository.get(Principal(user_id="foreign"), snapshot.agent_run_id)
        async with database.transaction() as connection:
            rows = await (
                await connection.execute(
                    "SELECT * FROM pii.outbox WHERE run_id=%s",
                    (snapshot.agent_run_id,),
                )
            ).fetchall()
            assert len(rows) == 1

    run(scenario())


def test_start_rollback_on_evidence_conflict(database, principal):
    async def scenario():
        await PostgresConversationRepository(database).append(
            principal, evidence(expression="prior")
        )
        with pytest.raises(PortError, match="EVIDENCE_IDEMPOTENCY_CONFLICT"):
            await admitted(database, principal)
        async with database.transaction() as connection:
            count = await (
                await connection.execute(
                    "SELECT count(*) AS total FROM pii.runs WHERE owner_scope=%s",
                    (owner_scope(principal),),
                )
            ).fetchone()
            assert count["total"] == 0

    run(scenario())


def test_resume_durable_replay_and_immutable_evidence(database, principal):
    async def scenario():
        repository, response = await waiting(database, principal)
        resumed = await repository.resume(response, evidence(ref="turn:2"), {"resumed": True})
        repository = PostgresRuntimeRepository(Database(DSN), versions())
        assert (
            await repository.resume(response, evidence(ref="turn:2"), {"resumed": True}) == resumed
        )
        assert resumed.revision == 2 and resumed.status == RunStatus.RUNNING
        metadata = await PostgresEvidenceMetadata(database).resolve(principal, "turn:2")
        assert metadata.kind == EvidenceKind.STRUCTURED_USER_RESPONSE
        assert (await repository.get(principal, response.agent_run_id)).working_state == {
            "resumed": True
        }

    run(scenario())


@pytest.mark.parametrize("identical", [True, False])
def test_simultaneous_resume(database, principal, identical):
    async def scenario():
        repository, response = await waiting(database, principal)
        outcomes = await asyncio.gather(
            *(
                repository.resume(
                    response.model_copy(
                        update={
                            "idempotency_key": "resume:1" if identical else f"resume:{i}",
                        }
                    ),
                    evidence(ref="turn:2"),
                    {"resumed": True},
                )
                for i in range(8)
            ),
            return_exceptions=True,
        )
        assert sum(not isinstance(value, Exception) for value in outcomes) == (
            8 if identical else 1
        )
        assert (await repository.get(principal, response.agent_run_id)).snapshot.revision == 2

    run(scenario())


def test_cancel_prevents_stale_resume(database, principal):
    async def scenario():
        repository, response = await waiting(database, principal)
        cancel = CancelRequest(
            agent_run_id=response.agent_run_id,
            principal=principal,
            expected_revision=1,
            idempotency_key="cancel:1",
        )
        cancelled = await repository.cancel(cancel)
        assert await repository.cancel(cancel) == cancelled
        with pytest.raises(PortError, match="RUN_NOT_WAITING"):
            await repository.resume(response, evidence(ref="turn:2"), {})
        assert await PostgresConversationRepository(database).get(principal, "turn:2") is None
        assert cancelled.status == RunStatus.CANCELLED

    run(scenario())


def test_resume_cancel_race(database, principal):
    async def scenario():
        repository, response = await waiting(database, principal)
        cancel = CancelRequest(
            agent_run_id=response.agent_run_id,
            principal=principal,
            expected_revision=1,
            idempotency_key="cancel:1",
        )
        outcomes = await asyncio.gather(
            repository.resume(response, evidence(ref="turn:2"), {}),
            repository.cancel(cancel),
            return_exceptions=True,
        )
        assert sum(not isinstance(value, Exception) for value in outcomes) == 1
        record = await repository.get(principal, response.agent_run_id)
        assert record.snapshot.revision == 2
        assert record.snapshot.status in {RunStatus.RUNNING, RunStatus.CANCELLED}

    run(scenario())


def test_incompatible_deployment_cannot_resume(database, principal):
    async def scenario():
        repository, response = await waiting(database, principal)
        repository = PostgresRuntimeRepository(
            database, versions().model_copy(update={"runtime": "v2"})
        )
        with pytest.raises(PortError, match="VERSION_INCOMPATIBLE"):
            await repository.resume(response, evidence(ref="turn:2"), {})
        assert (await repository.get(principal, response.agent_run_id)).snapshot.revision == 1

    run(scenario())


def test_resume_rollback_preserves_open_interaction(database, principal):
    async def scenario():
        repository, response = await waiting(database, principal)
        await PostgresConversationRepository(database).append(principal, evidence(ref="turn:2"))
        with pytest.raises(PortError, match="EVIDENCE_IDEMPOTENCY_CONFLICT"):
            await repository.resume(response, evidence(ref="turn:2"), {})
        assert (
            await repository.get(principal, response.agent_run_id)
        ).snapshot.status == RunStatus.WAITING_FOR_USER

    run(scenario())


def test_competing_worker_checkpoint(database, principal):
    async def scenario():
        repository, request, snapshot = await admitted(database, principal)
        record = await repository.get(principal, request.agent_run_id)
        changed = AgentRunRecord.model_validate(
            {
                **record.model_dump(),
                "updated_at": datetime.now(UTC),
                "snapshot": {**snapshot.model_dump(), "status": RunStatus.RUNNING, "revision": 1},
            }
        )
        outcomes = await asyncio.gather(
            repository.checkpoint(changed, 0),
            repository.checkpoint(changed, 0),
            return_exceptions=True,
        )
        assert sum(not isinstance(value, Exception) for value in outcomes) == 1

    run(scenario())


def test_operation_replay_and_budget_survive_repository_restart(database, principal):
    async def scenario():
        repository, request, snapshot = await admitted(
            database, principal, ResourceLimits(max_model_calls=1)
        )
        record = await repository.get(principal, request.agent_run_id)
        await repository.checkpoint(
            AgentRunRecord.model_validate(
                {
                    **record.model_dump(),
                    "snapshot": {
                        **snapshot.model_dump(),
                        "status": RunStatus.RUNNING,
                        "revision": 1,
                    },
                }
            ),
            0,
        )
        operation = RuntimeOperationRecord(
            agent_run_id=request.agent_run_id,
            operation_ref="model:1",
            kind=OperationKind.MODEL,
            request_fingerprint="digest",
            status=OperationStatus.STARTED,
        )
        claimed = await repository.begin_operation(principal, operation)
        with pytest.raises(PortError, match="AMBIGUOUS_OPERATION"):
            await repository.begin_operation(principal, operation)
        succeeded = RuntimeOperationRecord.model_validate(
            {
                **claimed.model_dump(),
                "status": OperationStatus.SUCCEEDED,
                "result": {"value": "result"},
            }
        )
        await repository.finish_operation(principal, succeeded, {"input_tokens": 10})
        repository = PostgresRuntimeRepository(Database(DSN), versions())
        replay = await repository.begin_operation(principal, operation)
        assert replay.result == succeeded.result
        assert replay.attempt_count == 1
        assert replay.usage == {"input_tokens": 10}
        assert (
            await repository.get(principal, request.agent_run_id)
        ).snapshot.usage.model_calls == 1
        with pytest.raises(PortError, match="MODEL_CALL_LIMIT"):
            await repository.begin_operation(
                principal, operation.model_copy(update={"operation_ref": "model:2"})
            )
        with pytest.raises(PortError, match="IDEMPOTENCY_CONFLICT"):
            await repository.begin_operation(
                principal, operation.model_copy(update={"request_fingerprint": "changed"})
            )

    run(scenario())


def test_database_failure_is_bounded():
    async def scenario():
        unavailable = Database("host=127.0.0.1 port=1 dbname=pib connect_timeout=1")
        with pytest.raises(PortError) as exception:
            async with unavailable.transaction():
                pass
        assert exception.value.error.category == ErrorCategory.PERSISTENCE_UNAVAILABLE

    run(scenario())


@pytest.mark.parametrize("commit_first", [True, False])
def test_running_cancel_orders_canonical_commit(database, principal, commit_first):
    async def scenario():
        runtime, start, snapshot = await admitted(database, principal)
        record = await runtime.get(principal, start.agent_run_id)
        await runtime.checkpoint(
            AgentRunRecord.model_validate(
                {
                    **record.model_dump(),
                    "snapshot": {
                        **snapshot.model_dump(),
                        "status": RunStatus.RUNNING,
                        "revision": 1,
                    },
                }
            ),
            0,
        )
        canonical = PostgresCanonicalIntentRepository(database, runtime_run_id=start.agent_run_id)
        receipt = await canonical.commit_next(command(principal)) if commit_first else None
        cancellation = CancelRequest(
            agent_run_id=start.agent_run_id,
            principal=principal,
            idempotency_key="cancel:running",
            expected_revision=1,
        )
        cancelled = await runtime.cancel(cancellation)
        assert cancelled.status == RunStatus.CANCELLED
        assert await runtime.cancel(cancellation) == cancelled
        if commit_first:
            assert (await canonical.commit_next(command(principal))).receipt == receipt.receipt
        else:
            with pytest.raises(PortError, match="CANONICAL_RUN_NOT_RUNNING"):
                await canonical.commit_next(command(principal))
            assert await canonical.current(principal, "conversation:1") is None

    run(scenario())


@pytest.mark.parametrize(
    "limits,attribution,kind,code",
    [
        ({"max_total_tokens": 50}, {"token_reservation": 51}, OperationKind.MODEL, "TOKEN_LIMIT"),
        ({"max_cost_usd": 0.01}, {"cost_reservation": 0.02}, OperationKind.MODEL, "COST_LIMIT"),
        (
            {"max_output_tokens": 5},
            {"max_output_tokens": 6},
            OperationKind.MODEL,
            "OUTPUT_TOKEN_LIMIT",
        ),
        ({"max_tool_calls": 0}, {}, OperationKind.CONTEXT, "CAPABILITY_CALL_LIMIT"),
    ],
)
def test_pre_call_budget_reservation_is_atomic(
    database, principal, limits, attribution, kind, code
):
    async def scenario():
        repository, start, snapshot = await admitted(database, principal, ResourceLimits(**limits))
        record = await repository.get(principal, start.agent_run_id)
        await repository.checkpoint(
            AgentRunRecord.model_validate(
                {
                    **record.model_dump(),
                    "snapshot": {
                        **snapshot.model_dump(),
                        "status": RunStatus.RUNNING,
                        "revision": 1,
                    },
                }
            ),
            0,
        )
        operation = RuntimeOperationRecord(
            agent_run_id=start.agent_run_id,
            operation_ref="budget:1",
            kind=kind,
            request_fingerprint="digest",
            status=OperationStatus.STARTED,
            attribution=attribution,
        )
        with pytest.raises(PortError, match=code):
            await repository.begin_operation(principal, operation)
        assert (await repository.get(principal, start.agent_run_id)).snapshot.usage.attempts == 0
        assert (
            await repository.operation(principal, start.agent_run_id, operation.operation_ref)
            is None
        )

    run(scenario())


@pytest.mark.parametrize("legacy_attribution", [False, True])
def test_model_gateway_replay_fingerprint_and_missing_usage_accounting(
    database, principal, legacy_attribution
):
    from pydantic import BaseModel

    from pib.adapters.postgres.telemetry import PostgresTelemetry
    from pib.model.models import ModelRequest, ModelResponse, ModelUsage
    from pib.runtime.model import DurableModelGateway

    class Output(BaseModel):
        value: int

    class Provider:
        calls = 0

        async def generate(self, request, output_type):
            self.calls += 1
            return ModelResponse(
                output={"value": 1}, provider="test", model="test", usage=ModelUsage()
            )

    async def scenario():
        repository, start, snapshot = await admitted(
            database, principal, ResourceLimits(max_model_calls=1)
        )
        record = await repository.get(principal, start.agent_run_id)
        await repository.checkpoint(
            AgentRunRecord.model_validate(
                {
                    **record.model_dump(),
                    "snapshot": {
                        **snapshot.model_dump(),
                        "status": RunStatus.RUNNING,
                        "revision": 1,
                    },
                }
            ),
            0,
        )
        provider = Provider()

        class LegacyBoundary:
            """Simulate the old gateway's attribution without changing persisted rows."""

            def __getattr__(self, name):
                return getattr(repository, name)

            async def begin_operation(self, owner, operation):
                return await repository.begin_operation(
                    owner,
                    operation.model_copy(
                        update={
                            "attribution": {
                                k: v
                                for k, v in operation.attribution.items()
                                if k != "instructions_sha256"
                            }
                        }
                    ),
                )

        gateway = DurableModelGateway(
            provider=provider,
            repository=LegacyBoundary() if legacy_attribution else repository,
            principal=principal,
            agent_run_id=start.agent_run_id,
            conversation_id="conversation:1",
            versions=versions(),
            telemetry=PostgresTelemetry(database.dsn),
            input_token_price_usd=0.000002,
            output_token_price_usd=0.00001,
        )
        request = ModelRequest(
            operation_ref="model:durable",
            instructions="Frozen instructions",
            input_json='{"a":1,"b":2}',
            prompt_version="v1",
            output_schema_version="v1",
            max_output_tokens=2,
        )
        first = await gateway.generate(request, Output)
        gateway.repository = PostgresRuntimeRepository(Database(DSN), versions())
        reordered = request.model_copy(update={"input_json": '{"b":2, "a":1}'})
        assert await gateway.generate(reordered, Output) == first
        assert provider.calls == 1
        usage = (await repository.get(principal, start.agent_run_id)).snapshot.usage
        assert usage.input_tokens > 0 and usage.output_tokens == 2 and usage.cost_usd > 0
        stored = await repository.operation(principal, start.agent_run_id, request.operation_ref)
        assert stored.attribution["usage_estimated"] is True
        if legacy_attribution:
            assert "instructions_sha256" not in stored.attribution
        else:
            assert stored.attribution["instructions_sha256"] == request.instructions_sha256
        assert stored.usage["cost_usd"] == usage.cost_usd
        with pytest.raises(PortError, match="IDEMPOTENCY_CONFLICT"):
            await gateway.generate(request.model_copy(update={"instructions": "Changed"}), Output)
        assert provider.calls == 1

    run(scenario())
