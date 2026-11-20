"""Real PostgreSQL synthetic research lifecycle tests, without external calls."""

import asyncio
import os
from pathlib import Path
from uuid import uuid4

import pytest
from psycopg.types.json import Jsonb

from pib.adapters.postgres.database import Database, owner_scope
from pib.adapters.postgres.research import PostgresResearchRepository, PostgresResearchRetention
from pib.adapters.postgres.tracking import PostgresTrackingRepository
from pib.application.models import ChangeCommand
from pib.application.orchestration.service import ApplicationOrchestrator
from pib.bootstrap.durable_runtime import deployed_versions
from pib.core.canonicalization import CanonicalIntent
from pib.core.errors import PortError
from pib.core.research import CanonicalIntentLink
from pib.identity.models import AuthorizationDecision, Principal
from pib.persistence.research import ResearchAdmission, ResearchPublication
from pib.runtime.policy import fingerprint
from tests.unit.test_canonicalization import request_data
from tests.unit.test_research_contracts import fixture_objects

DSN = os.environ.get("PIB_TEST_POSTGRES_DSN")
pytestmark = pytest.mark.skipif(not DSN, reason="PIB_TEST_POSTGRES_DSN required")


def run(coroutine):
    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
        return runner.run(coroutine)


class RetentionPolicy:
    def __init__(self, allowed=True):
        self.allowed = allowed
        self.calls = []

    async def authorize(self, request):
        self.calls.append(request)
        return AuthorizationDecision(
            allowed=self.allowed, policy_version="synthetic", reason_code="TEST"
        )


async def setup(principal=None, semantic_payload=None, *, database=None):
    database = database or Database(DSN)
    await database.migrate_all(Path("migrations"))
    principal = principal or Principal(user_id="research-test:" + uuid4().hex)
    tracking = PostgresTrackingRepository(database)
    orchestrator = ApplicationOrchestrator(None, deployed_versions("test", "test"))
    record = orchestrator.create_record(principal, "Synthetic owned information need")
    canonical_ref = "intent:" + uuid4().hex
    data = request_data()
    canonical = CanonicalIntent.model_validate(
        {
            "conversation_id": record.start.input["conversation_id"],
            "intent_semantics_version": "v0.1",
            "semantic_payload": semantic_payload
            or {
                key: value
                for key, value in data["proposal"]["semantic_payload"].items()
                if key != "revision"
            },
            "provenance_refs": ["turn:current"],
            "formation_attribution": {
                **data["version_attribution"],
                "proposal_revision": 1,
                "fidelity_reviewed_revision": 1,
            },
            "committed_by": principal.model_dump(),
            "operation_ref": "synthetic:accept",
            "authorization_policy_version": "synthetic",
            "canonical_ref": canonical_ref,
            "version": 1,
        }
    )
    async with database.transaction() as cx:
        await cx.execute(
            "INSERT INTO pii.canonical_heads VALUES(%s,%s,1)",
            (owner_scope(principal), canonical.conversation_id),
        )
        await cx.execute(
            "INSERT INTO pii.canonical_versions VALUES(%s,%s,1,%s)",
            (
                owner_scope(principal),
                canonical.conversation_id,
                Jsonb(canonical.model_dump(mode="json")),
            ),
        )
    record = record.model_copy(
        update={"state": "saved", "canonical_ref": canonical_ref, "canonical_version": 1}
    )
    await tracking.create(record)
    command = ResearchAdmission(
        run_ref="research:" + uuid4().hex,
        tracking_ref=record.id,
        intent=CanonicalIntentLink(canonical_ref=canonical_ref, canonical_version=1),
        expected_edit_token=record.edit_token,
        runtime_run_ref="runtime:" + uuid4().hex,
        idempotency_key="research-start",
    )
    repository = PostgresResearchRepository(database)
    observation, assessment, outcome, briefing = fixture_objects()
    outcome = outcome.model_copy(update={"run_ref": command.run_ref, "intent": command.intent})
    briefing = briefing.model_copy(update={"run_ref": command.run_ref, "intent": command.intent})
    publication = ResearchPublication(outcome=outcome, briefing=briefing, assessments=(assessment,))
    return (
        database,
        principal,
        tracking,
        orchestrator,
        record,
        command,
        repository,
        observation,
        publication,
    )


def test_admission_source_and_publication_idempotency():
    async def exercise():
        db, p, _, _, _, cmd, repo, source, result = await setup()
        admitted = await asyncio.gather(*(repo.admit(p, cmd) for _ in range(3)))
        assert admitted[0] == admitted[1] == admitted[2]
        assert (admitted[0].expires_at - admitted[0].created_at).days == 30
        await asyncio.gather(*(repo.store_observation(p, cmd.run_ref, source) for _ in range(3)))
        await asyncio.gather(*(repo.publish(p, cmd.run_ref, result) for _ in range(3)))
        assert await PostgresResearchRepository(db).get(p, cmd.run_ref) == result
        with pytest.raises(PortError, match="IDEMPOTENCY_CONFLICT"):
            await repo.admit(p, cmd.model_copy(update={"runtime_run_ref": "runtime:changed"}))
        with pytest.raises(PortError, match="IDEMPOTENCY_CONFLICT"):
            await repo.store_observation(
                p, cmd.run_ref, source.model_copy(update={"source_title": "changed"})
            )
        changed = result.model_copy(
            update={"briefing": result.briefing.model_copy(update={"title": "changed"})}
        )
        with pytest.raises(PortError, match="IDEMPOTENCY_CONFLICT"):
            await repo.publish(p, cmd.run_ref, changed)
        with pytest.raises(PortError, match="RESEARCH_ALREADY_PUBLISHED"):
            await repo.store_observation(
                p, cmd.run_ref, source.model_copy(update={"observation_ref": "source:new"})
            )

    run(exercise())


@pytest.mark.parametrize(
    "foreign", [Principal(user_id="other"), Principal(user_id="other", tenant_id="tenant")]
)
def test_foreign_owner_cannot_read_admit_write_or_publish(foreign):
    async def exercise():
        _, p, _, _, _, cmd, repo, source, result = await setup()
        await repo.admit(p, cmd)
        await repo.store_observation(p, cmd.run_ref, source)
        await repo.publish(p, cmd.run_ref, result)
        for identity in (foreign, p.model_copy(update={"tenant_id": "different"})):
            assert await repo.get(identity, cmd.run_ref) is None
            for call in (
                repo.admit(identity, cmd),
                repo.store_observation(identity, cmd.run_ref, source),
                repo.publish(identity, cmd.run_ref, result),
            ):
                with pytest.raises(PortError, match="RESEARCH_UNAVAILABLE"):
                    await call

    run(exercise())


def test_owned_persisted_sources_and_exact_lineage_required():
    async def exercise():
        _, p, _, _, _, cmd, repo, source, result = await setup()
        await repo.admit(p, cmd)
        with pytest.raises(ValueError, match="missing source"):
            await repo.publish(p, cmd.run_ref, result)
        await repo.store_observation(p, cmd.run_ref, source)
        bad = result.model_copy(
            update={"outcome": result.outcome.model_copy(update={"run_ref": "research:other"})}
        )
        with pytest.raises(PortError, match="RESEARCH_LINEAGE_MISMATCH"):
            await repo.publish(p, cmd.run_ref, bad)
        await repo.publish(p, cmd.run_ref, result)

    run(exercise())


def test_source_from_another_run_cannot_support_publication_and_live_data_is_not_purged():
    async def exercise():
        db, p, _, _, _, cmd, repo, source, result = await setup()
        await repo.admit(p, cmd)
        await repo.store_observation(p, cmd.run_ref, source)
        other = cmd.model_copy(
            update={
                "run_ref": "research:" + uuid4().hex,
                "runtime_run_ref": "runtime:" + uuid4().hex,
                "idempotency_key": "another-run",
            }
        )
        await repo.admit(p, other)
        other_result = result.model_copy(
            update={
                "outcome": result.outcome.model_copy(update={"run_ref": other.run_ref}),
                "briefing": result.briefing.model_copy(update={"run_ref": other.run_ref}),
            }
        )
        with pytest.raises(ValueError, match="missing source"):
            await repo.publish(p, other.run_ref, other_result)
        await repo.publish(p, cmd.run_ref, result)
        assert await PostgresResearchRetention(db, RetentionPolicy()).expire(p, "live") == (0, 0)
        assert await repo.get(p, cmd.run_ref) == result

    run(exercise())


@pytest.mark.parametrize("field", ["expected_edit_token", "intent"])
def test_wrong_edit_token_or_canonical_version_cannot_be_admitted(field):
    async def exercise():
        _, p, _, _, _, cmd, repo, _, _ = await setup()
        value = (
            "stale-token"
            if field == "expected_edit_token"
            else cmd.intent.model_copy(update={"canonical_version": 2})
        )
        with pytest.raises(PortError, match="RESEARCH_UNAVAILABLE"):
            await repo.admit(p, cmd.model_copy(update={field: value}))

    run(exercise())


@pytest.mark.parametrize("change", ["edit", "delete"])
def test_publication_racing_edit_or_deletion_never_remains_visible(change):
    async def exercise():
        db, p, tracking, orchestrator, record, cmd, repo, source, result = await setup()
        await repo.admit(p, cmd)
        await repo.store_observation(p, cmd.run_ref, source)
        if change == "edit":
            mutation = tracking.change(
                p,
                ChangeCommand(
                    tracking_id=record.id,
                    expected_token=record.edit_token,
                    message_fingerprint="synthetic:edit",
                    record=orchestrator.change_record(record, "Changed information need"),
                ),
            )
        else:
            mutation = tracking.remove(p, record.id)
        results = await asyncio.gather(
            repo.publish(p, cmd.run_ref, result), mutation, return_exceptions=True
        )
        assert not isinstance(results[1], Exception)
        assert results[0] is None or isinstance(results[0], PortError)
        assert await repo.get(p, cmd.run_ref) is None
        for operation in (
            repo.admit(p, cmd),
            repo.store_observation(p, cmd.run_ref, source),
            repo.publish(p, cmd.run_ref, result),
        ):
            with pytest.raises(PortError, match="RESEARCH_UNAVAILABLE"):
                await operation
        async with db.transaction() as cx:
            assert await (
                await cx.execute(
                    "SELECT 1 FROM pii.retention_run_revocations "
                    "WHERE owner_scope=%s AND run_id=%s",
                    (owner_scope(p), cmd.runtime_run_ref),
                )
            ).fetchone()
            assert await (
                await cx.execute(
                    "SELECT 1 FROM pii.canonical_versions WHERE owner_scope=%s", (owner_scope(p),)
                )
            ).fetchone()

    run(exercise())


@pytest.mark.parametrize("change", ["edit", "delete"])
def test_admission_racing_tracking_mutation_cannot_admit_current_research(change):
    async def exercise():
        _, p, tracking, orchestrator, record, cmd, repo, _, _ = await setup()
        mutation = (
            tracking.remove(p, record.id)
            if change == "delete"
            else tracking.change(
                p,
                ChangeCommand(
                    tracking_id=record.id,
                    expected_token=record.edit_token,
                    message_fingerprint="synthetic:edit",
                    record=orchestrator.change_record(record, "Edited"),
                ),
            )
        )
        results = await asyncio.gather(repo.admit(p, cmd), mutation, return_exceptions=True)
        assert not isinstance(results[1], Exception)
        assert await repo.get(p, cmd.run_ref) is None
        with pytest.raises(PortError, match="RESEARCH_UNAVAILABLE"):
            await repo.admit(p, cmd)

    run(exercise())


def test_retention_is_authorized_idempotent_and_blocks_resurrection():
    async def exercise():
        db, p, tracking, _, record, cmd, repo, source, result = await setup()
        await repo.admit(p, cmd)
        await repo.store_observation(p, cmd.run_ref, source)
        await repo.publish(p, cmd.run_ref, result)
        denied = RetentionPolicy(False)
        with pytest.raises(PortError, match="RESEARCH_RETENTION_DENIED"):
            await PostgresResearchRetention(db, denied).expire(p, "denied")
        assert await repo.get(p, cmd.run_ref) == result
        await tracking.remove(p, record.id)
        policy = RetentionPolicy()
        retention = PostgresResearchRetention(db, policy)
        assert await retention.expire(p, "purge") == (2, 0)
        assert await retention.expire(p, "purge") == (2, 0)
        assert policy.calls[0].action == "pii.evidence.expire"
        assert await retention.expire(Principal(user_id="other"), "purge") == (0, 0)
        assert await repo.get(p, cmd.run_ref) is None
        with pytest.raises(PortError, match="RESEARCH_UNAVAILABLE"):
            await repo.store_observation(p, cmd.run_ref, source)
        with pytest.raises(PortError):
            async with db.transaction() as cx:
                await cx.execute(
                    "INSERT INTO pii.research_observations VALUES (%s,%s,%s,%s,%s)",
                    (
                        owner_scope(p),
                        cmd.run_ref,
                        source.observation_ref,
                        "held",
                        Jsonb(source.model_dump(mode="json")),
                    ),
                )
        async with db.transaction() as cx:
            row = await (
                await cx.execute(
                    "SELECT admission FROM pii.research_runs WHERE owner_scope=%s AND run_ref=%s",
                    (owner_scope(p), cmd.run_ref),
                )
            ).fetchone()
            assert row["admission"] == cmd.model_dump(mode="json")
            assert not await (
                await cx.execute(
                    "SELECT 1 FROM pii.research_observations WHERE owner_scope=%s",
                    (owner_scope(p),),
                )
            ).fetchone()

    run(exercise())


def test_active_runtime_defers_physical_purge_but_not_revocation():
    async def exercise():
        db, p, tracking, _, record, cmd, repo, source, result = await setup()
        await repo.admit(p, cmd)
        await repo.store_observation(p, cmd.run_ref, source)
        await repo.publish(p, cmd.run_ref, result)
        async with db.transaction() as cx:
            await cx.execute(
                "INSERT INTO pii.runs(run_id,owner_scope,conversation_id,revision,"
                "status,record,workflow_id) VALUES(%s,%s,%s,0,'RUNNING','{}',%s)",
                (
                    cmd.runtime_run_ref,
                    owner_scope(p),
                    record.start.input["conversation_id"],
                    uuid4().hex,
                ),
            )
        await tracking.remove(p, record.id)
        retention = PostgresResearchRetention(db, RetentionPolicy())
        assert await retention.expire(p, "pending") == (0, 1)
        assert await repo.get(p, cmd.run_ref) is None
        async with db.transaction() as cx:
            assert await (
                await cx.execute(
                    "SELECT 1 FROM pii.research_publications WHERE owner_scope=%s AND run_ref=%s",
                    (owner_scope(p), cmd.run_ref),
                )
            ).fetchone()
            await cx.execute(
                "UPDATE pii.runs SET status='CANCELLED' WHERE run_id=%s", (cmd.runtime_run_ref,)
            )
        assert await retention.expire(p, "after-cancellation") == (2, 0)
        assert await retention.expire(p, "pending") == (0, 1)

    run(exercise())


def test_ordinary_writer_cannot_delete_artifacts_forge_audit_or_purge():
    async def exercise():
        db, p, _, _, _, cmd, repo, source, result = await setup()
        await repo.admit(p, cmd)
        await repo.store_observation(p, cmd.run_ref, source)
        await repo.publish(p, cmd.run_ref, result)
        for statement in (
            "DELETE FROM pii.research_observations WHERE owner_scope=%s",
            "UPDATE pii.research_observations SET body='{}' WHERE owner_scope=%s",
            "DELETE FROM pii.research_runs WHERE owner_scope=%s",
            "INSERT INTO pii.research_retention_audit VALUES(%s,'forged',0,0,now())",
        ):
            with pytest.raises(PortError):
                async with db.transaction() as cx:
                    await cx.execute(statement, (owner_scope(p),))
        with pytest.raises(PortError):
            async with db.transaction() as cx:
                await cx.execute("SET LOCAL ROLE pg_read_all_data")
                await cx.execute(
                    "SELECT * FROM pii.purge_research_artifacts(%s,'denied')", (owner_scope(p),)
                )
        assert await repo.get(p, cmd.run_ref) == result

    run(exercise())


def test_expired_research_is_unreadable_unwritable_and_purgeable():
    async def exercise():
        db, p, _, _, record, cmd, repo, source, result = await setup()
        # Synthetic initial admission with a short, valid server-side deadline.
        # No trigger disabling or immutable-timestamp mutation is used.
        async with db.transaction() as cx:
            await cx.execute(
                "INSERT INTO pii.research_runs(owner_scope,run_ref,tracking_ref,conversation_id,"
                "canonical_ref,canonical_version,edit_token,runtime_run_ref,idempotency_key,"
                "fingerprint,admission,expires_at) "
                "VALUES(%s,%s,%s,%s,%s,1,%s,%s,%s,%s,%s,now()+interval '2 seconds')",
                (
                    owner_scope(p),
                    cmd.run_ref,
                    cmd.tracking_ref,
                    record.start.input["conversation_id"],
                    cmd.intent.canonical_ref,
                    cmd.expected_edit_token,
                    cmd.runtime_run_ref,
                    cmd.idempotency_key,
                    fingerprint(cmd.model_dump(mode="json")),
                    Jsonb(cmd.model_dump(mode="json")),
                ),
            )
        await repo.store_observation(p, cmd.run_ref, source)
        await repo.publish(p, cmd.run_ref, result)
        # A request started before expiry must still fail after waiting for a lock.
        async with db.transaction() as cx:
            await cx.execute(
                "SELECT 1 FROM pii.tracking WHERE owner_scope=%s AND id=%s FOR UPDATE",
                (owner_scope(p), record.id),
            )
            pending = asyncio.create_task(repo.publish(p, cmd.run_ref, result))
            await asyncio.sleep(2.1)
        with pytest.raises(PortError, match="RESEARCH_UNAVAILABLE"):
            await pending
        from pib.adapters.postgres.research_execution import PostgresResearchSessions

        with pytest.raises(PortError, match="RESEARCH_UNAVAILABLE"):
            await PostgresResearchSessions(db).retained_record(p, cmd.run_ref)
        assert await repo.get(p, cmd.run_ref) is None
        with pytest.raises(PortError, match="RESEARCH_UNAVAILABLE"):
            await repo.publish(p, cmd.run_ref, result)
        assert await PostgresResearchRetention(db, RetentionPolicy()).expire(p, "expiry") == (2, 0)

    run(exercise())
