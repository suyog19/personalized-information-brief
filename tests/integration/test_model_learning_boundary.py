"""Real PostgreSQL and production learner, fixed ModelPort wire outputs."""

import asyncio
import os
from pathlib import Path
from uuid import uuid4

import pytest

from pib.adapters.postgres.database import Database
from pib.adapters.postgres.learning_evidence import PostgresLearningEvidence
from pib.adapters.postgres.telemetry import PostgresTelemetry
from pib.adapters.postgres.user_knowledge import PostgresUserKnowledgeRepository
from pib.bootstrap.user_understanding import (
    compose_model_learning_runtime,
    semantic_learning_versions,
)
from pib.identity.models import Principal
from pib.runtime.models import ResourceLimits, StartRequest
from tests.runtime.support import TestAuthorization, TestLearningPrivacy, TestRestoreFence
from tests.unit.test_knowledge_learning_agent import FixedModel, output

DSN = os.environ.get("PIB_TEST_POSTGRES_DSN")
pytestmark = pytest.mark.skipif(not DSN, reason="PIB_TEST_POSTGRES_DSN required")


@pytest.mark.parametrize(
    "kind",
    [
        "valid",
        "invalid-reference",
        "rejected",
        "revise",
        "no-change",
        "privacy-denied",
        "tiny-budget",
        "deletion-during-call",
    ],
)
def test_model_result_is_screened_before_ledger_and_atomic_commit(kind):
    class Deny:
        async def permit_narrative(self, principal, prose):
            return False

    async def exercise():
        database = Database(DSN)
        await database.migrate_all(Path("migrations"))
        p = Principal(user_id="runtime-test:" + uuid4().hex)
        repo = PostgresUserKnowledgeRepository(database)
        await repo.set_controls(p, learning=True, personalization=True)
        generation = await repo.generation(p)
        await PostgresLearningEvidence(database).append(
            p,
            ref="e",
            sanitized_excerpt="Synthetic professional context",
            source_ref="synthetic",
            expected_generation=generation,
        )
        value = output()
        if kind == "invalid-reference":
            value["changes"][0]["supporting_evidence_refs"] = ["invented"]
        if kind in {"rejected", "revise"}:
            value["semantic_review"]["outcome"] = "REJECT" if kind == "rejected" else "REVISE"
        if kind == "no-change":
            value.update(assessment="NO_CHANGE", changes=[])
        model = FixedModel(value)
        if kind == "deletion-during-call":
            original = model.generate

            async def deleting(request, output_type):
                await repo.clear_all(p)
                return await original(request, output_type)

            model.generate = deleting
        runtime = compose_model_learning_runtime(
            database=database,
            model=model,
            provider_name="fixed",
            model_name="fixed",
            privacy=Deny() if kind == "privacy-denied" else TestLearningPrivacy(),
            authorization=TestAuthorization(),
            telemetry=PostgresTelemetry(DSN),
            restore_fence=TestRestoreFence(),
            input_token_price_usd=0.0000004,
            output_token_price_usd=0.0000016,
        )
        start = StartRequest(
            agent_run_id="run:" + uuid4().hex,
            principal=p,
            agent_definition="knowledge-learning-v0.1",
            idempotency_key="start",
            input={
                "evidence_refs": ["e"],
                "mode": "IMMEDIATE",
                "event_ref": "event",
                "expected_generation": generation,
            },
            versions=semantic_learning_versions("fixed", "fixed"),
            limits=ResourceLimits(max_cost_usd=0.00000001 if kind == "tiny-budget" else 0.1),
        )
        await runtime.service.start(start)
        result = await runtime.service.advance(start.agent_run_id)
        assert result["status"] == (
            "FAILED"
            if kind in {"invalid-reference", "privacy-denied", "tiny-budget"}
            else "COMPLETED"
        )
        assert len(await repo.list_active(p)) == (1 if kind == "valid" else 0)
        assert model.calls == (0 if kind == "tiny-budget" else 1)
        if result["status"] == "COMPLETED":
            await runtime.service.advance(start.agent_run_id)
            assert model.calls == 1
        async with database.transaction() as cx:
            row = await (
                await cx.execute(
                    "SELECT record->'result' AS result FROM pii.operations WHERE run_id=%s",
                    (start.agent_run_id,),
                )
            ).fetchone()
            if kind in {"invalid-reference", "privacy-denied"}:
                assert row["result"] is None
            if kind in {"rejected", "revise"}:
                assert "Qualified synthetic context" not in str(row["result"])

    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
        runner.run(exercise())
