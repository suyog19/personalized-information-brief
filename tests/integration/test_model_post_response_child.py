"""Transactional nested-operation identity/capacity fences, no semantic or paid calls."""

import asyncio
import os
from pathlib import Path
from uuid import uuid4

import pytest

from pib.adapters.postgres.database import Database
from pib.adapters.postgres.runtime import PostgresRuntimeRepository
from pib.core.errors import PortError
from pib.identity.models import Principal
from pib.runtime.models import ResourceLimits, StartRequest
from pib.runtime.records import RuntimeOperationRecord
from tests.integration.test_postgres_runtime import evidence, versions
from tests.integration.test_research_storage import run

DSN = os.environ.get("PIB_TEST_POSTGRES_DSN")
pytestmark = pytest.mark.skipif(not DSN, reason="isolated PostgreSQL required")


async def fixture(*, enabled=True, calls=6):
    db = Database(DSN)
    await db.migrate_all(Path("migrations"))
    owner = Principal(user_id="child-operation-test:" + uuid4().hex)
    envelope = versions()
    if enabled:
        envelope = envelope.model_copy(
            update={
                "capability_versions": {
                    **envelope.capability_versions,
                    "model-post-response-child": "v0.1",
                }
            }
        )
    repo = PostgresRuntimeRepository(db, envelope)
    start = StartRequest(
        agent_run_id="run:" + uuid4().hex,
        principal=owner,
        agent_definition="test",
        idempotency_key="start",
        input={"text": "Synthetic operation test"},
        versions=envelope,
        limits=ResourceLimits(max_model_calls=calls, max_total_tokens=20000, max_cost_usd=1),
    )
    snapshot = await repo.create(
        start, "synthetic-conversation", evidence("synthetic-conversation"), {}
    )
    record = await repo.get(owner, snapshot.agent_run_id)
    await repo.checkpoint(
        record.model_copy(
            update={
                "snapshot": snapshot.model_copy(
                    update={
                        "status": "RUNNING",
                        "revision": 1,
                    }
                )
            }
        ),
        0,
    )
    parent = await repo.begin_operation(
        owner,
        RuntimeOperationRecord(
            agent_run_id=start.agent_run_id,
            operation_ref="parent",
            kind="MODEL",
            status="STARTED",
            request_fingerprint="synthetic-parent-digest",
            attribution={"token_reservation": 100, "cost_reservation": 0.01},
        ),
    )
    return db, repo, owner, parent


def child(parent, *, marked=True):
    return RuntimeOperationRecord(
        agent_run_id=parent.agent_run_id,
        operation_ref="parent:post-response:1",
        kind="MODEL",
        status="STARTED",
        request_fingerprint="synthetic-child-digest",
        attribution={
            "token_reservation": 200,
            "cost_reservation": 0.02,
            **(
                {
                    "model_parent": {
                        "operation_ref": parent.operation_ref,
                        "request_fingerprint": parent.request_fingerprint,
                        "response_fingerprint": "a" * 64,
                    }
                }
                if marked
                else {}
            ),
        },
    )


def test_exact_child_is_admitted_once_with_both_holds_and_durable_replay():
    async def exercise():
        db, repo, owner, parent = await fixture()
        with pytest.raises(PortError, match="UNRESOLVED_EXTERNAL_OPERATION"):
            await repo.begin_operation(owner, child(parent))
        marked = await repo.register_model_child(
            owner,
            parent.agent_run_id,
            parent.operation_ref,
            "parent:post-response:1",
            "a" * 64,
        )
        assert (
            await repo.register_model_child(
                owner,
                parent.agent_run_id,
                parent.operation_ref,
                "parent:post-response:1",
                "a" * 64,
            )
            == marked
        )
        results = await asyncio.gather(
            repo.begin_operation(owner, child(parent)),
            repo.begin_operation(owner, child(parent)),
            return_exceptions=True,
        )
        assert len([r for r in results if isinstance(r, PortError)]) == 1
        claimed = next(r for r in results if not isinstance(r, Exception))
        current = await repo.get(owner, parent.agent_run_id)
        assert current.snapshot.usage.model_calls == 2
        assert current.snapshot.usage.reserved_tokens == 300
        assert current.snapshot.usage.reserved_cost_usd == pytest.approx(0.03)
        with pytest.raises(PortError, match="AMBIGUOUS_OPERATION"):
            await repo.begin_operation(owner, parent)
        with pytest.raises(PortError, match="MODEL_CHILD_BINDING_INVALID"):
            await repo.register_model_child(
                owner, parent.agent_run_id, "parent", "other-child", "a" * 64
            )
        with pytest.raises(PortError, match="MODEL_CHILD_BINDING_CONFLICT"):
            await repo.register_model_child(
                owner, parent.agent_run_id, "parent", "parent:post-response:1", "b" * 64
            )
        with pytest.raises(PortError, match="MODEL_CHILD_PARENT_INVALID"):
            await repo.register_model_child(
                owner,
                parent.agent_run_id,
                claimed.operation_ref,
                claimed.operation_ref + ":post-response:1",
                "a" * 64,
            )
        await repo.finish_operation(
            owner,
            claimed.model_copy(
                update={
                    "status": "SUCCEEDED",
                    "result": {"decision": "PERMIT"},
                }
            ),
            {"input_tokens": 30, "output_tokens": 20, "cost_usd": 0.001},
        )
        current = await repo.get(owner, parent.agent_run_id)
        assert current.snapshot.usage.reserved_tokens == 100
        await repo.finish_operation(
            owner,
            parent.model_copy(
                update={
                    "status": "SUCCEEDED",
                    "result": {"value": "checked synthetic result"},
                }
            ),
            {"input_tokens": 30, "output_tokens": 20, "cost_usd": 0.002},
        )
        cold = PostgresRuntimeRepository(db, current.snapshot.versions)
        replay = await cold.begin_operation(owner, child(parent))
        assert replay.status == "SUCCEEDED"
        retained_parent = await cold.begin_operation(owner, parent)
        assert retained_parent.attribution["model_child"] == marked.attribution["model_child"]
        final = await cold.get(owner, parent.agent_run_id)
        assert final.snapshot.usage.model_calls == 2
        assert final.snapshot.usage.cost_usd == pytest.approx(0.003)
        assert final.snapshot.usage.reserved_tokens == final.snapshot.usage.reserved_cost_usd == 0

    run(exercise())


@pytest.mark.parametrize("mode", ["legacy", "foreign", "calls", "unbound", "wrong-parent"])
def test_child_cannot_bypass_version_ownership_capacity_or_unknown_work(mode):
    async def exercise():
        _, repo, owner, parent = await fixture(
            enabled=mode != "legacy", calls=1 if mode == "calls" else 6
        )
        if mode in {"legacy", "foreign"}:
            actor = Principal(user_id="other-owner") if mode == "foreign" else owner
            with pytest.raises(PortError):
                await repo.register_model_child(
                    actor, parent.agent_run_id, "parent", "parent:post-response:1", "a" * 64
                )
        else:
            await repo.register_model_child(
                owner, parent.agent_run_id, "parent", "parent:post-response:1", "a" * 64
            )
            proposed = child(parent, marked=mode != "unbound")
            if mode == "wrong-parent":
                proposed.attribution["model_parent"]["request_fingerprint"] = "foreign-digest"
            with pytest.raises(PortError):
                await repo.begin_operation(owner, proposed)
        current = await repo.get(owner, parent.agent_run_id)
        assert current.snapshot.usage.model_calls == 1
        assert current.snapshot.usage.reserved_tokens == 100

    run(exercise())
