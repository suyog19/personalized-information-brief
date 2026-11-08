"""PR136 correlation/cardinality and application-call eligibility regressions."""

import base64
import os
from dataclasses import replace
from datetime import UTC, datetime
from uuid import uuid4

import httpx
import pytest
from psycopg.types.json import Jsonb

from pib.adapters.postgres.database import owner_scope
from pib.adapters.postgres.tracking import PostgresTrackingRepository
from pib.api.product_api import ProductAPI
from pib.application.models import TrackingRecord
from pib.model.execution_trace import invocation_context, model_call_context, trace
from pib.runtime.models import ResourceLimits, StartRequest
from pib.runtime.policy import fingerprint
from pib.runtime.records import RuntimeOperationRecord
from tests.integration.test_execution_trace_postgres import diagnostic_admin, fixture
from tests.integration.test_global_source_storage_postgres import fixture as research_fixture
from tests.integration.test_postgres_runtime import versions
from tests.integration.test_research_storage import run
from tests.unit.test_operator_model_dispatch import request

pytestmark = pytest.mark.skipif(not os.getenv("PIB_TEST_POSTGRES_DSN"), reason="isolated test PG")


async def tracking(db, owner, run_id, conversation):
    record = TrackingRecord(
        id="trk_" + uuid4().hex,
        start=StartRequest(
            agent_run_id=run_id,
            principal=owner,
            agent_definition="semantic-v0.4",
            idempotency_key="synthetic",
            input={"conversation_id": conversation},
            versions=versions(),
            limits=ResourceLimits(),
        ),
        created_at=datetime.now(UTC),
    )
    await PostgresTrackingRepository(db).create(record)
    return record


async def operation(db, run_id):
    ref = "synthetic:model:" + uuid4().hex
    receipt = RuntimeOperationRecord(
        agent_run_id=run_id,
        operation_ref=ref,
        kind="MODEL",
        status="SUCCEEDED",
        attempt_count=1,
        request_fingerprint=fingerprint(ref),
        attribution={"financial_outcome": "RECORDED", "cost_reservation": 0.1},
        usage={"cost_usd": 0.02},
    )
    async with db.transaction() as cx:
        await cx.execute(
            "INSERT INTO pii.operations VALUES(%s,%s,%s,%s)",
            (
                run_id,
                ref,
                receipt.request_fingerprint,
                Jsonb(receipt.model_dump(mode="json")),
            ),
        )
    return receipt


def test_shared_conversation_never_multiplies_finance_or_misassociates_tracking():
    async def exercise():
        db, owner, sink, invocation = await fixture()
        unrelated = await tracking(
            db, owner, "unrelated:" + uuid4().hex, invocation.conversation_id
        )
        exact = await tracking(db, owner, invocation.run_id, invocation.conversation_id)
        receipt = await operation(db, invocation.run_id)
        listing = await sink.index(owner, {"run": invocation.run_id})
        assert len(listing["financial"]["operations"]) == 1
        assert listing["financial"]["summary"]["logical_model_operations"] == 1
        assert (
            listing["financial"]["operations"][0]["latest_attempt_settled_accounting_usd"] == 0.02
        )
        assert len(listing["gaps"]) == 1
        assert (await sink.index(owner, {"tracking": unrelated.id}))["gaps"] == []
        assert (await sink.index(owner, {"tracking": unrelated.id}))["financial"][
            "operations"
        ] == []
        assert len((await sink.index(owner, {"tracking": exact.id}))["gaps"]) == 1
        with invocation_context(replace(invocation, operation_ref=receipt.operation_ref)):
            await trace("REQUEST", artifact={"synthetic": "final arguments"})
        event = (await sink.index(owner, {"run": invocation.run_id}))["items"][0]
        assert event["tracking_ref"] == exact.id
        assert (await sink.index(owner, {"tracking": unrelated.id}))["items"] == []
        # Two records claiming the exact run are explicitly ambiguous, never arbitrary.
        await tracking(db, owner, invocation.run_id, invocation.conversation_id)
        another = replace(invocation, trace_id=uuid4().hex)
        with invocation_context(another):
            await trace("REQUEST", artifact={"synthetic": "ambiguous ownership"})
        all_rows = await sink.index(owner, {"run": invocation.run_id})
        assert all_rows["items"][-1]["tracking_ref"] is None
        assert all_rows["financial"]["summary"]["logical_model_operations"] == 1

    run(exercise())


def test_research_authoritative_tracking_and_ledger_are_not_multiplied_by_conversation():
    async def exercise():
        values, sessions, launch, _, _, _ = await research_fixture()
        db, owner = values[:2]
        owner = owner.model_copy(update={"roles": ("ADMIN",)})
        async with db.transaction() as cx:
            record = await (
                await cx.execute(
                    "SELECT conversation_id FROM pii.runs WHERE run_id=%s",
                    (launch.start.agent_run_id,),
                )
            ).fetchone()
        other = await tracking(db, owner, "other:" + uuid4().hex, record["conversation_id"])
        await tracking(db, owner, "another:" + uuid4().hex, record["conversation_id"])
        receipt = await operation(db, launch.start.agent_run_id)
        await sessions.reserve(
            owner, launch, receipt.operation_ref, 0.1, receipt.request_fingerprint
        )
        await sessions.settle(owner, launch, receipt.operation_ref, 0.02)
        from pib.adapters.postgres.execution_trace import PostgresExecutionTrace

        sink = PostgresExecutionTrace(db)
        listing = await sink.index(owner, {"run": launch.admission.run_ref})
        assert listing["financial"]["summary"]["logical_model_operations"] == 1
        assert listing["financial"]["summary"]["research_ledger_settled_accounting_usd"] == 0.02
        assert len(listing["gaps"]) == 1
        assert (await sink.index(owner, {"tracking": other.id}))["financial"]["operations"] == []

    run(exercise())


def test_application_api_calls_without_runtime_are_retained_with_operation_and_request_identity():
    async def exercise():
        db, owner, sink, invocation = await fixture()

        class Authentication:
            async def authenticate(self, token):
                return owner

        class Knowledge:
            async def view(self, principal):
                for n in range(2):
                    call = request().model_copy(update={"operation_ref": f"application:call:{n}"})
                    with model_call_context(call):
                        await trace("REQUEST", artifact={"synthetic": n})
                        await trace("RESPONSE", artifact=b'{ "original": true }\n')
                return {"status": "synthetic-success"}

        api = ProductAPI(None, Authentication(), Knowledge(), trace_service=invocation.recorder)
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=api), base_url="http://test"
        ) as c:
            response = await c.get(
                "/api/v1/knowledge", headers={"Authorization": "Bearer synthetic"}
            )
        assert response.status_code == 200
        rows = (await sink.index(owner, {"user": owner.user_id}))["items"]
        assert len(rows) == 4 and len({r["trace_id"] for r in rows}) == 2
        assert len({r["runtime_run_ref"] for r in rows}) == 1
        assert {r["operation_ref"] for r in rows} == {"application:call:0", "application:call:1"}
        for row in rows:
            assert (await sink.artifact(diagnostic_admin(owner), row["id"]))[
                "capture_status"
            ] == "COMPLETE"
            assert row["execution_kind"] == "APPLICATION" and row["tracking_ref"] is None
        async with db.transaction() as cx:
            actual = await (
                await cx.execute(
                    "SELECT 1 FROM pii.runs WHERE run_id=%s", (rows[0]["runtime_run_ref"],)
                )
            ).fetchone()
            assert actual is None

    run(exercise())


def test_application_calls_keep_explicit_tracking_privacy_and_revocation_fences():
    async def exercise():
        db, owner, sink, invocation = await fixture()
        unrelated = await tracking(db, owner, "other:" + uuid4().hex, invocation.conversation_id)
        exact = await tracking(db, owner, invocation.run_id, invocation.conversation_id)
        app = replace(
            invocation,
            run_id="application:" + uuid4().hex,
            execution_kind="APPLICATION",
            tracking_ref=exact.id,
        )
        with invocation_context(app):
            await trace("RESPONSE", artifact=b'{ "original": true }\n')
        row = (await sink.index(owner, {"run": app.run_id}))["items"][0]
        assert row["tracking_ref"] == exact.id and row["tracking_ref"] != unrelated.id
        assert (
            base64.b64decode((await sink.artifact(diagnostic_admin(owner), row["id"]))["base64"])
            == b'{ "original": true }\n'
        )
        privacy = replace(
            app, trace_id=uuid4().hex, schema_version="typed-task-privacy-decision-v0.2"
        )
        with invocation_context(privacy):
            await trace("REQUEST", artifact={"synthetic": "unreviewed"})
        assert (await sink.index(owner, {"run": app.run_id}))["items"][-1]["event"][
            "capture_status"
        ] == "COMPLETE"
        async with db.transaction() as cx:
            await cx.execute("UPDATE pii.tracking SET removed_at=now() WHERE id=%s", (exact.id,))
        assert (await sink.artifact(diagnostic_admin(owner), row["id"]))[
            "capture_status"
        ] == "WITHHELD_BY_POLICY"
        assert (await sink.index(owner, {"run": app.run_id}))["financial"]["operations"] == []

    run(exercise())


@pytest.mark.parametrize("origin", ["conversation", "feedback"])
def test_exact_derived_runtime_relationships_keep_their_tracking_filter(origin):
    async def exercise():
        db, owner, sink, invocation = await fixture()
        exact = await tracking(db, owner, "parent:" + uuid4().hex, invocation.conversation_id)
        unrelated = await tracking(db, owner, "other:" + uuid4().hex, invocation.conversation_id)
        scope, ref = owner_scope(owner), "synthetic:" + uuid4().hex
        async with db.transaction() as cx:
            if origin == "conversation":
                await cx.execute(
                    "INSERT INTO pii.conversation_threads(owner_scope,thread_ref,tracking_ref,"
                    "brief_ref,request_key,request_fingerprint,fence,state,policy_ref,expires_at) "
                    "VALUES(%s,%s,%s,%s,%s,%s,'{}','ACTIVE',"
                    "'user-understanding-phase2-review-and-phase3-handoff-v0.1:section-7:pilot-history',"
                    "now()+interval '1 day')",
                    (scope, ref, exact.id, ref, ref, ref),
                )
                await cx.execute(
                    "INSERT INTO pii.conversation_turns(owner_scope,thread_ref,turn_ref,"
                    "request_key,"
                    "request_fingerprint,revision,state,response_code) "
                    "VALUES(%s,%s,%s,%s,%s,1,'ADMITTED','UNAVAILABLE')",
                    (scope, ref, ref, ref, ref),
                )
                await cx.execute(
                    "INSERT INTO pii.conversation_executions(owner_scope,thread_ref,turn_ref,"
                    "run_ref,request,request_fingerprint,state,mode,"
                    "historical_authorized,expires_at) "
                    "VALUES(%s,%s,%s,%s,'{}',%s,'ADMITTED','QUESTION',false,"
                    "now()+interval '1 day')",
                    (scope, ref, ref, invocation.run_id, ref),
                )
            else:
                await cx.execute(
                    "INSERT INTO pii.feedback_learning_origins(owner_scope,feedback_ref,"
                    "tracking_ref,edit_token,canonical_ref,canonical_version,captured_at) "
                    "VALUES(%s,%s,%s,%s,%s,1,now())",
                    (scope, ref, exact.id, ref, ref),
                )
                await cx.execute(
                    "INSERT INTO pii.feedback_private_dependencies(owner_scope,run_id,"
                    "feedback_ref,learning_required) VALUES(%s,%s,%s,false)",
                    (scope, invocation.run_id, ref),
                )
        await operation(db, invocation.run_id)
        matched = await sink.index(owner, {"tracking": exact.id})
        assert matched["financial"]["summary"]["logical_model_operations"] == 1
        assert len(matched["gaps"]) == 1
        assert (await sink.index(owner, {"tracking": unrelated.id}))["financial"][
            "operations"
        ] == []

    run(exercise())


def test_application_identity_retains_explicit_erasure_and_restore_revocation():
    async def exercise():
        db, owner, sink, invocation = await fixture()
        async with db.transaction() as cx:
            await cx.execute(
                "INSERT INTO pii.user_knowledge_generations(tenant_scope,owner_scope) "
                "VALUES('synthetic',%s)",
                (owner_scope(owner),),
            )
        restored = True

        async def restore():
            return restored

        sink.restore_check = restore
        app = replace(
            invocation,
            run_id="application:" + uuid4().hex,
            execution_kind="APPLICATION",
            expected_generations=(0,),
        )
        with invocation_context(app):
            await trace("RESPONSE", artifact=b'{"synthetic":"retained"}')
        row = (await sink.index(owner, {"run": app.run_id}))["items"][0]
        assert (await sink.artifact(diagnostic_admin(owner), row["id"]))[
            "capture_status"
        ] == "COMPLETE"
        restored = False
        assert (await sink.artifact(diagnostic_admin(owner), row["id"]))[
            "capture_status"
        ] == "WITHHELD_BY_POLICY"
        restored = True
        async with db.transaction() as cx:
            await cx.execute(
                "SELECT pii.erase_llm_trace_owner(owner_scope) FROM "
                "pii.user_knowledge_generations WHERE owner_scope=%s",
                (owner_scope(owner),),
            )
            copies = await (
                await cx.execute(
                    "SELECT count(*) AS n FROM pii.llm_trace_payloads WHERE event_id=%s",
                    (row["id"],),
                )
            ).fetchone()
            assert copies["n"] == 0
        assert (await sink.artifact(diagnostic_admin(owner), row["id"]))[
            "capture_status"
        ] == "WITHHELD_BY_POLICY"

    run(exercise())
