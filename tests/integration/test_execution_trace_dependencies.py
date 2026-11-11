"""Post-response privacy, generation and authoritative financial trace fences."""

import asyncio
import json
import os
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from uuid import uuid4

import pytest
from psycopg.types.json import Jsonb

from pib.adapters.postgres.database import owner_scope
from pib.adapters.postgres.execution_trace import PostgresExecutionTrace
from pib.model.execution_trace import (
    ExecutionTraceService,
    Invocation,
    flush_trace,
    invocation_context,
    model_call_context,
    prepare_trace,
    trace,
)
from pib.persistence.models import ConversationEvidence
from pib.runtime.execution import RuntimeService
from pib.runtime.models import RunStatus
from pib.runtime.policy import fingerprint
from pib.runtime.records import AgentRunRecord, RuntimeOperationRecord
from tests.integration.test_execution_trace_postgres import diagnostic_admin, fixture
from tests.integration.test_global_source_storage_postgres import fixture as sources
from tests.integration.test_research_storage import run
from tests.unit.test_operator_model_dispatch import request

pytestmark = pytest.mark.skipif(
    not os.environ.get("PIB_TEST_POSTGRES_DSN"), reason="disposable PostgreSQL required"
)


def test_generic_conversation_source_purge_invalidates_trace_copy():
    async def exercise():
        db, owner, sink, invocation = await fixture()
        with invocation_context(invocation):
            await trace("REQUEST", artifact={"input": "Synthetic conversation context"})
        event = (await sink.index(owner, {"run": invocation.run_id}))["items"][0]
        assert (await sink.artifact(diagnostic_admin(owner), event["id"]))[
            "capture_status"
        ] == "COMPLETE"
        async with db.transaction() as cx:
            refs = await (
                await cx.execute(
                    "SELECT evidence_ref FROM pii.llm_trace_evidence_refs WHERE trace_id=%s",
                    (invocation.trace_id,),
                )
            ).fetchall()
            assert refs
            # Simulate the existing controlled purge role on this test owner's
            # synthetic source; saved references must deny after the row is gone.
            await cx.execute("SET LOCAL ROLE pii_evidence_lifecycle")
            await cx.execute(
                "DELETE FROM pii.evidence WHERE owner_scope=%s AND conversation_id=%s",
                (owner_scope(owner), invocation.conversation_id),
            )
        assert (await sink.artifact(diagnostic_admin(owner), event["id"]))[
            "capture_status"
        ] == "WITHHELD_BY_POLICY"
        async with db.transaction() as cx:
            purged = await (
                await cx.execute(
                    "SELECT pii.purge_llm_trace_payloads(%s) AS n", (owner_scope(owner),)
                )
            ).fetchone()
            assert purged["n"] == 1

    run(exercise())


def test_generic_conversation_expired_source_withholds_new_capture():
    async def exercise():
        db, owner, sink, invocation = await fixture()
        async with db.transaction() as cx:
            await cx.execute(
                "INSERT INTO pii.evidence(owner_scope,evidence_ref,conversation_id,body,"
                "metadata,created_at) SELECT owner_scope,evidence_ref||':aged',conversation_id,"
                "body,metadata,now()-interval '31 days' FROM pii.evidence "
                "WHERE owner_scope=%s AND conversation_id=%s",
                (owner_scope(owner), invocation.conversation_id),
            )
        with invocation_context(invocation):
            await trace("REQUEST", artifact={"input": "Synthetic expired context"})
        event = (await sink.index(owner, {"run": invocation.run_id}))["items"][0]
        assert event["event"]["capture_status"] == "WITHHELD_BY_POLICY"

    run(exercise())


def test_restore_preflight_holds_no_retention_lock_and_cleanup_failure_cannot_block_revocation():
    async def exercise():
        db, owner, sink, invocation = await fixture()
        scope = owner_scope(owner)
        async with db.transaction() as cx:
            await cx.execute(
                "INSERT INTO pii.user_knowledge_generations(tenant_scope,owner_scope) "
                "VALUES('synthetic',%s)",
                (scope,),
            )
        checks = []

        async def restored():
            async with db.transaction() as cx:
                row = await (
                    await cx.execute(
                        "SELECT pg_try_advisory_xact_lock("
                        "hashtextextended(%s||':retention',0)) AS free",
                        (scope,),
                    )
                ).fetchone()
                checks.append(row["free"])
                return row["free"]

        sink.restore_check = restored
        with invocation_context(invocation):
            await trace("REQUEST", artifact={"input": "Synthetic revocable context"})
        event = (await sink.index(owner, {"run": invocation.run_id}))["items"][0]
        assert (await sink.artifact(diagnostic_admin(owner), event["id"]))[
            "capture_status"
        ] == "COMPLETE"
        assert checks == [True, True]
        # Test-only injected diagnostic DELETE failure, scoped to this event.
        async with db.transaction() as cx:
            await cx.execute(
                "CREATE OR REPLACE FUNCTION public.trace_test_delete_failure() RETURNS trigger "
                "LANGUAGE plpgsql AS $$ BEGIN RAISE EXCEPTION 'synthetic'; END $$"
            )
            await cx.execute(
                f"CREATE TRIGGER trace_test_delete_failure BEFORE DELETE ON pii.llm_trace_payloads "
                f"FOR EACH ROW WHEN (OLD.event_id={event['id']}) "
                "EXECUTE FUNCTION public.trace_test_delete_failure()"
            )
        try:
            async with db.transaction() as cx:
                await cx.execute(
                    "SELECT pii.erase_llm_trace_owner(owner_scope) FROM "
                    "pii.user_knowledge_generations "
                    "WHERE owner_scope=%s",
                    (scope,),
                )
            assert (await sink.artifact(diagnostic_admin(owner), event["id"]))[
                "capture_status"
            ] == "WITHHELD_BY_POLICY"
        finally:
            async with db.transaction() as cx:
                await cx.execute("DROP TRIGGER trace_test_delete_failure ON pii.llm_trace_payloads")
                await cx.execute("DROP FUNCTION public.trace_test_delete_failure()")
        async with db.transaction() as cx:
            purged = await (
                await cx.execute("SELECT pii.purge_llm_trace_payloads(%s) AS n", (scope,))
            ).fetchone()
            assert purged["n"] == 1

    run(exercise())


def test_checkpoint_generation_does_not_suppress_buffered_learning_call():
    async def exercise():
        db, owner, sink, invocation = await fixture()
        scope = owner_scope(owner)
        async with db.transaction() as cx:
            await cx.execute(
                "INSERT INTO pii.user_knowledge_generations(tenant_scope,owner_scope) "
                "VALUES('synthetic',%s)",
                (scope,),
            )
            stored = await (
                await cx.execute(
                    "SELECT record FROM pii.runs WHERE run_id=%s", (invocation.run_id,)
                )
            ).fetchone()

        async def restored():
            return True

        sink.restore_check = restored
        record = AgentRunRecord.model_validate(stored["record"]).model_copy(
            update={"working_state": {"expected_generation": 0}}
        )
        context = RuntimeService.trace_context(
            SimpleNamespace(trace_service=invocation.recorder), record
        )
        assert context.expected_generations == (0,)
        with invocation_context(context):
            await prepare_trace()
            with model_call_context(request()):
                await trace("REQUEST", artifact={"current_narratives": ["Synthetic old narrative"]})
                await trace("RESPONSE", artifact={"output": "Synthetic replacement"})
            async with db.transaction() as cx:
                await cx.execute(
                    "UPDATE pii.user_knowledge_generations SET generation=1 WHERE owner_scope=%s",
                    (scope,),
                )
            await flush_trace()
        listing = await sink.index(owner, {"run": invocation.run_id})
        assert len(listing["items"]) == 2
        assert all(e["event"]["capture_status"] == "COMPLETE" for e in listing["items"])
        async with db.transaction() as cx:
            retained = await (
                await cx.execute(
                    "SELECT count(*) AS n FROM pii.llm_trace_payloads p JOIN "
                    "pii.llm_trace_events e "
                    "ON e.id=p.event_id JOIN pii.llm_trace_invocations t USING(trace_id) "
                    "WHERE t.owner_scope=%s",
                    (scope,),
                )
            ).fetchone()
        assert retained["n"] == 2

    run(exercise())


def test_private_dev_passage_diagnostics_preserve_original_storage_and_access():
    async def exercise():
        values, sessions, launch, _, result, permit = await sources()
        db, owner = values[:2]
        owner = owner.model_copy(update={"roles": ("ADMIN",)})
        await sessions.store_source(owner, launch.admission.run_ref, result.observation, permit)
        assert not permit.display_excerpt
        sink = PostgresExecutionTrace(db)
        sink.source_check = sessions.source_storage_check
        current = await sink.settings(owner)
        if not current["enabled"]:
            await sink.settings(owner, {"enabled": True, "expected_version": current["version"]})
        invocation = Invocation(
            owner,
            launch.start.agent_run_id,
            "source:conversation",
            "source:release",
            "prompt:v1",
            "schema:v1",
            recorder=ExecutionTraceService(sink),
        )
        with invocation_context(invocation):
            await trace(
                "REQUEST", artifact={"input": json.dumps({"passage": result.observation.excerpt})}
            )
        listing = await sink.index(owner, {"run": launch.admission.run_ref})
        event = listing["items"][0]
        assert event["event"]["capture_status"] == "COMPLETE"
        artifact = await sink.artifact(diagnostic_admin(owner), event["id"])
        assert artifact["capture_status"] == "COMPLETE"
        async with db.transaction() as cx:
            original = await (
                await cx.execute(
                    "SELECT body FROM pii.llm_trace_payloads WHERE event_id=%s", (event["id"],)
                )
            ).fetchone()
        assert (
            json.loads(json.loads(original["body"])["input"])["passage"]
            == result.observation.excerpt
        )

    run(exercise())


def test_current_financial_projection_reads_live_settlement_and_unknown_exposure():
    async def exercise():
        values, sessions, launch, _, _, _ = await sources()
        db, owner = values[:2]
        owner = owner.model_copy(update={"roles": ("ADMIN",)})
        cases = [
            ("before", "FAILED", "NOT_DISPATCHED", 0.0),
            ("settled", "SUCCEEDED", "RECORDED", 0.02),
            ("unknown", "FAILED", "UNRESOLVED", None),
        ]
        for name, status, outcome, cost in cases:
            operation_ref = "synthetic:financial:" + name
            digest = fingerprint(operation_ref)
            await sessions.reserve(owner, launch, operation_ref, 0.1, digest)
            operation = RuntimeOperationRecord(
                agent_run_id=launch.start.agent_run_id,
                operation_ref=operation_ref,
                kind="MODEL",
                status=status,
                attempt_count=1,
                request_fingerprint=digest,
                attribution={"financial_outcome": outcome, "cost_reservation": 0.1},
                usage={"cost_usd": cost} if cost is not None else {},
            )
            async with db.transaction() as cx:
                await cx.execute(
                    "INSERT INTO pii.operations VALUES(%s,%s,%s,%s)",
                    (
                        launch.start.agent_run_id,
                        operation_ref,
                        digest,
                        Jsonb(operation.model_dump(mode="json")),
                    ),
                )
            if cost is not None:
                await sessions.settle(owner, launch, operation_ref, cost)
        before = await sessions.financial_status(owner, launch.admission.run_ref)
        listing = await PostgresExecutionTrace(db).index(owner, {"run": launch.admission.run_ref})
        current = listing["financial"]["summary"]
        assert current["logical_model_operations"] == 3
        assert current["known_currently_reserved_usd"] == pytest.approx(0.1)
        assert current["known_unresolved_reservation_ceiling_usd"] == pytest.approx(0.1)
        assert current["research_ledger_settled_accounting_usd"] == pytest.approx(0.02)
        assert current["unknown_reserved_operations"] == 0
        assert listing["financial"]["actual_provider_billed_usd"] is None
        assert before == await sessions.financial_status(owner, launch.admission.run_ref)
        assert len(listing["gaps"]) == 3

    run(exercise())


def test_historical_dependency_survives_checkpoint_change_and_purges_at_source_deadline():
    async def exercise():
        values, sessions, prior, operations, result, permit = await sources()
        db, owner = values[:2]
        owner = owner.model_copy(update={"roles": ("ADMIN",)})
        run_ref, runtime_ref, command_ref = ("history-trace:" + uuid4().hex for _ in range(3))
        admission = prior.admission.model_copy(
            update={
                "run_ref": run_ref,
                "runtime_run_ref": runtime_ref,
                "idempotency_key": command_ref,
            }
        )
        start = prior.start.model_copy(
            update={
                "agent_run_id": runtime_ref,
                "idempotency_key": command_ref,
                "input": {**prior.start.input, "run_ref": run_ref},
            }
        )
        child = prior.model_copy(update={"admission": admission, "start": start})
        await sessions.admit(owner, child)
        consumer = type(operations)(db, start.versions)
        consumer.source_check = operations.source_check
        conversation = "history-trace-conversation:" + uuid4().hex
        await consumer.create(
            start,
            conversation,
            ConversationEvidence(
                evidence_ref=conversation,
                conversation_id=conversation,
                original_expression="Synthetic retained-history trace",
                role="research_command",
            ),
            {"historical_refs": [prior.admission.run_ref]},
        )
        permit = permit.model_copy(update={"expires_at": datetime.now(UTC) + timedelta(seconds=3)})
        await sessions.store_source(owner, prior.admission.run_ref, result.observation, permit)
        sink = PostgresExecutionTrace(db)
        sink.source_check = sessions.source_storage_check
        current = await sink.settings(owner)
        if not current["enabled"]:
            await sink.settings(owner, {"enabled": True, "expected_version": current["version"]})
        invocation = Invocation(
            owner,
            runtime_ref,
            conversation,
            "synthetic:history-model",
            "prompt:v1",
            "schema:v1",
            recorder=ExecutionTraceService(sink),
        )
        with invocation_context(invocation):
            await trace("REQUEST", artifact={"input": "Synthetic retained historical context"})
        listing = await sink.index(owner, {"run": run_ref})
        event = listing["items"][0]
        assert (await sink.artifact(diagnostic_admin(owner), event["id"]))[
            "capture_status"
        ] == "COMPLETE"
        record = await consumer.get(owner, runtime_ref)
        await consumer.checkpoint(
            record.model_copy(
                update={
                    "working_state": {},
                    "snapshot": record.snapshot.model_copy(
                        update={
                            "revision": record.snapshot.revision + 1,
                            "status": RunStatus.RUNNING,
                        }
                    ),
                }
            ),
            record.snapshot.revision,
        )
        await asyncio.sleep(3.1)
        assert (await sink.artifact(diagnostic_admin(owner), event["id"]))[
            "capture_status"
        ] == "WITHHELD_BY_POLICY"
        async with db.transaction() as cx:
            deleted = await (
                await cx.execute(
                    "SELECT pii.purge_llm_trace_payloads(%s) AS n", (owner_scope(owner),)
                )
            ).fetchone()
            assert deleted["n"] == 1
            current = await (
                await cx.execute(
                    "SELECT revoked_at,expires_at>now() AS live "
                    "FROM pii.research_runs WHERE run_ref=%s AND owner_scope=%s",
                    (run_ref, owner_scope(owner)),
                )
            ).fetchone()
            assert current["revoked_at"] is None and current["live"]

    run(exercise())
