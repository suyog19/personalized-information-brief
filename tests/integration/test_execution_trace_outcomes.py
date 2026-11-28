"""Admin run outcomes over real isolated PostgreSQL: projection, scope and route."""

import os
from uuid import uuid4

import httpx
import pytest
from psycopg.types.json import Jsonb

from pib.adapters.postgres.database import owner_scope
from pib.adapters.postgres.execution_trace import PostgresExecutionTrace
from pib.adapters.postgres.operator_controls import PostgresOperatorProviderControls
from pib.api.product_api import ProductAPI
from pib.application.models import ProductError
from pib.identity.models import Principal
from tests.integration.test_postgres_runtime import admitted
from tests.integration.test_research_storage import run, setup

pytestmark = pytest.mark.skipif(not os.getenv("PIB_TEST_POSTGRES_DSN"), reason="isolated TEST PG")


async def failed_research_run():
    """One research run that failed at the proposal; its review call was never traced."""
    db, owner, _, _, _, command, repository, _, _ = await setup()
    _, _, snapshot = await admitted(db, owner, idempotency_key="outcomes:" + uuid4().hex)
    runtime_ref = snapshot.agent_run_id
    admission = command.model_copy(update={"runtime_run_ref": runtime_ref})
    await repository.admit(owner, admission)
    ref = admission.run_ref
    scope = owner_scope(owner)
    operations = {
        f"{ref}:research-action:0:decide": 1000,
        f"{ref}:research-action:1:decide": 1400,
        f"{ref}:research-action:1:propose": 1600,
    }
    async with db.transaction() as cx:
        await cx.execute(
            "UPDATE pii.runs SET status='FAILED',record=jsonb_set(jsonb_set(jsonb_set("
            "record,'{snapshot,status}','\"FAILED\"'),'{snapshot,error}',%s),"
            "'{snapshot,usage}',record->'snapshot'->'usage' || %s) WHERE run_id=%s",
            (
                Jsonb(
                    {
                        "code": "local_schema_validation",
                        "category": "INVALID_STRUCTURED_OUTPUT",
                        "operation_ref": f"{ref}:research-action:1:propose",
                    }
                ),
                Jsonb({"model_calls": 3, "tool_calls": 1, "input_tokens": 4000}),
                runtime_ref,
            ),
        )
        for operation_ref, tokens in operations.items():
            await cx.execute(
                "INSERT INTO pii.operations(run_id,operation_ref,fingerprint,record) "
                "VALUES(%s,%s,%s,%s)",
                (
                    runtime_ref,
                    operation_ref,
                    "fixture",
                    Jsonb(
                        {
                            "kind": "MODEL",
                            "status": "SUCCEEDED",
                            "attempt_count": 1,
                            "usage": {
                                "input_tokens": tokens,
                                "output_tokens": 20,
                                "latency_ms": 700,
                            },
                        }
                    ),
                ),
            )
        # Only the two research steps reached the trace index.
        for operation_ref in list(operations)[:2]:
            trace_id = uuid4().hex
            await cx.execute(
                "INSERT INTO pii.llm_trace_invocations(trace_id,owner_scope,principal,"
                "runtime_run_ref,conversation_id,tracking_ref,research_run_ref,operation_ref,"
                "prompt_version,schema_version) VALUES(%s,%s,%s,%s,'',%s,%s,%s,'p:v1','s:v1')",
                (
                    trace_id,
                    scope,
                    Jsonb(owner.model_dump(mode="json")),
                    runtime_ref,
                    admission.tracking_ref,
                    ref,
                    operation_ref,
                ),
            )
            for event in ("REQUEST", "RESPONSE"):
                await cx.execute(
                    "INSERT INTO pii.llm_trace_events(trace_id,attempt,event,occurred_at) "
                    "VALUES(%s,1,%s,now())",
                    (
                        trace_id,
                        Jsonb(
                            {
                                "event": event,
                                "provider_usage": {"input_tokens": operations[operation_ref]},
                            }
                        ),
                    ),
                )
    return db, owner, ref


def admin_of(owner, tenant=None):
    return Principal(
        user_id="outcomes-admin", tenant_id=tenant or owner.tenant_id, roles=("ADMIN",)
    )


def test_outcome_stage_reason_coverage_and_steps_from_receipts():
    async def exercise():
        db, owner, ref = await failed_research_run()
        sink = PostgresExecutionTrace(db)
        listing = await sink.outcomes(admin_of(owner), {"run": ref})
        assert listing["more"] is False
        [item] = listing["items"]
        assert item["research_run_ref"] == ref
        assert (item["outcome"], item["stage"]) == ("FAILED", "proposal")
        assert item["reason"] == {
            "code": "local_schema_validation",
            "category": "INVALID_STRUCTURED_OUTPUT",
        }
        assert item["usage"]["model_calls"] == 3
        coverage = item["trace_coverage"]
        assert coverage["status"] == "PARTIAL"
        assert (coverage["captured_model_attempts"], coverage["expected_model_attempts"]) == (2, 3)
        assert coverage["captured_input_tokens"] == 2400
        assert coverage["missing_stages"] == ["proposal"]
        assert [(o["step"], o["stage"], o["input_tokens"]) for o in item["model_operations"]] == [
            (0, "research step", 1000),
            (1, "research step", 1400),
            (1, "proposal", 1600),
        ]
        assert {o["latency_ms"] for o in item["model_operations"]} == {700}
        assert item["review"] is None and item["evidence"] is None
        assert item["costs"] == {
            "model_usd": None,
            "tool_usd": None,
        }  # fixture receipts carry no cost
        assert item["tools"] == {
            "searches": 0,
            "search_failures": 0,
            "inspections": 0,
            "inspections_blocked": 0,
        }
        assert listing["summary"]["review_verdicts"] == {"NOT_REVIEWED": 1}
        assert item["captured_prompt_versions"] == ["p:v1"]
        assert listing["summary"]["failure_groups"] == [
            {
                "code": "local_schema_validation",
                "category": "INVALID_STRUCTURED_OUTPUT",
                "stage": "proposal",
                "runs": 1,
            }
        ]
        # Other tenants and non-admins see nothing; filters are validated.
        foreign = await sink.outcomes(admin_of(owner, "different-tenant"), {"run": ref})
        assert foreign["items"] == []
        with pytest.raises(ProductError, match="NOT_FOUND"):
            await sink.outcomes(Principal(user_id=owner.user_id), {"run": ref})
        with pytest.raises(ProductError, match="INVALID_REQUEST"):
            await sink.outcomes(admin_of(owner), {"after": "x"})

    run(exercise())


def test_outcomes_route_is_admin_only_and_validates_query():
    async def exercise():
        db, owner, ref = await failed_research_run()
        admin = admin_of(owner)

        class Authentication:
            async def authenticate(self, token):
                return admin if token == "admin" else Principal(user_id=owner.user_id)

        api = ProductAPI(
            None,
            Authentication(),
            execution_trace=PostgresExecutionTrace(db),
            administration=PostgresOperatorProviderControls(db),
        )
        path = "/api/v1/admin/llm-traces/outcomes"
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=api), base_url="http://test"
        ) as client:
            denied = await client.get(path, headers={"Authorization": "Bearer user"})
            assert denied.status_code == 404
            result = await client.get(
                path, params={"run": ref}, headers={"Authorization": "Bearer admin"}
            )
            assert result.status_code == 200
            assert "no-store" in result.headers["cache-control"]
            assert [i["outcome"] for i in result.json()["items"]] == ["FAILED"]
            for query in ("run=a&run=b", "view=needs"):
                invalid = await client.get(
                    f"{path}?{query}", headers={"Authorization": "Bearer admin"}
                )
                assert invalid.status_code == 400

    run(exercise())
