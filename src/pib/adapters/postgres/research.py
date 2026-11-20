"""Research storage and narrowly authorized retention; no agent or provider execution."""

from typing import Any

from psycopg import AsyncConnection
from psycopg.types.json import Jsonb

from pib.adapters.postgres.database import Database, owner_scope
from pib.core.errors import ErrorCategory, PortError
from pib.core.research import SourceObservation, validate_briefing_references
from pib.identity.models import AuthorizationRequest, Principal
from pib.identity.ports import AuthorizationPort
from pib.persistence.research import ResearchAdmission, ResearchPublication, ResearchStorageRecord
from pib.runtime.policy import fail, fingerprint

Connection = AsyncConnection[dict[str, Any]]


def unavailable() -> PortError:
    return fail(ErrorCategory.INVALID_OPERATION, "RESEARCH_UNAVAILABLE")


async def latest_research_launch(
    cx: Connection, scope: str, tracking_ref: str, *, on_demand_only: bool = False
) -> dict[str, Any] | None:
    return await (
        await cx.execute(
            "SELECT l.body, r.run_ref, s.status FROM pii.research_launches l "
            "JOIN pii.research_runs r USING(owner_scope,run_ref) "
            "JOIN pii.tracking t ON t.owner_scope=r.owner_scope AND t.id=r.tracking_ref "
            "LEFT JOIN pii.runs s ON s.run_id=r.runtime_run_ref "
            "WHERE l.owner_scope=%s AND r.tracking_ref=%s AND t.removed_at IS NULL "
            "AND t.record->>'canonical_ref'=r.canonical_ref "
            "AND (t.record->>'canonical_version')::int=r.canonical_version "
            "AND t.record->>'edit_token'=r.edit_token "
            "AND r.admission->>'focused_scope_ref' IS NULL "
            "AND COALESCE(l.body->'start'->'input'->>'purpose','research')<>'fulfilment' "
            "AND (NOT %s OR l.body->'start'->'input'->>'execution_key' IS NULL) "
            "ORDER BY r.created_at DESC,r.run_ref DESC LIMIT 1",
            (scope, tracking_ref, on_demand_only),
        )
    ).fetchone()


async def retained_run(cx: Connection, scope: str, run_ref: str) -> dict[str, Any]:
    """Owner/version/retention authority to read; never authority to execute."""
    row = await (
        await cx.execute(
            "SELECT tracking_ref FROM pii.research_runs WHERE owner_scope=%s AND run_ref=%s",
            (scope, run_ref),
        )
    ).fetchone()
    if row is None:
        raise unavailable()
    tracking = await (
        await cx.execute(
            "SELECT record FROM pii.tracking WHERE owner_scope=%s AND id=%s "
            "AND removed_at IS NULL FOR UPDATE",
            (scope, row["tracking_ref"]),
        )
    ).fetchone()
    row = await (
        await cx.execute(
            "SELECT * FROM pii.research_runs WHERE owner_scope=%s AND run_ref=%s "
            "AND revoked_at IS NULL FOR UPDATE",
            (scope, run_ref),
        )
    ).fetchone()
    if row is None or tracking is None:
        raise unavailable()
    live = await (
        await cx.execute("SELECT %s>clock_timestamp() AS live", (row["expires_at"],))
    ).fetchone()
    if live is None or not live["live"]:
        raise unavailable()
    world = await (
        await cx.execute("SELECT to_regprocedure('pii.world_context_live(text,text)') AS available")
    ).fetchone()
    if world and world["available"]:
        allowed = await (
            await cx.execute("SELECT pii.world_context_live(%s,%s) AS live", (scope, run_ref))
        ).fetchone()
        if not allowed or not allowed["live"]:
            raise unavailable()
    if row["admission"].get("focused_scope_ref") is not None:
        await cx.execute("SELECT pii.check_research_live(%s,%s)", (scope, run_ref))
        return row
    record = tracking["record"]
    if (
        record["state"] != "saved"
        or record["canonical_ref"] != row["canonical_ref"]
        or record["canonical_version"] != row["canonical_version"]
        or record["edit_token"] != row["edit_token"]
    ):
        raise unavailable()
    return row


async def locked_run(cx: Connection, scope: str, run_ref: str) -> dict[str, Any]:
    """Execution authority additionally requires the live schedule fence."""
    row = await retained_run(cx, scope, run_ref)
    # A scheduled command may race with pause/complete after admission. Reuse the
    # tracking lock so lifecycle controls fence every paid operation/publication.
    schema = await (
        await cx.execute("SELECT to_regclass('pii.fulfilment_schedules') AS available")
    ).fetchone()
    scheduled = None
    if schema and schema["available"]:
        scheduled = await (
            await cx.execute(
                "SELECT l.body->'start'->'input'->>'execution_key' AS key "
                "FROM pii.research_launches l WHERE l.owner_scope=%s AND l.run_ref=%s",
                (scope, run_ref),
            )
        ).fetchone()
    if scheduled and scheduled["key"]:
        key = scheduled["key"]
        permit = await (
            await cx.execute(
                "SELECT 1 FROM pii.fulfilment_schedules s "
                "LEFT JOIN pii.fulfilment_occurrences o USING(owner_scope,schedule_ref) "
                "WHERE s.owner_scope=%s AND "
                "(s.schedule_ref=split_part(%s,':',1) OR o.occurrence_ref=%s) "
                "AND ((s.schedule_ref=split_part(%s,':',1) AND s.body->>'status' "
                "IN ('ASSESSING','BLOCKED','ACTIVE','UNSUPPORTED','EXPIRED')) "
                "OR (o.occurrence_ref=%s AND s.body->>'status'='ACTIVE' "
                "AND pii.fulfilment_plan_valid(s.owner_scope,s.body) "
                "AND (s.body->'recurrence'->>'expires_at' IS NULL OR "
                "(s.body->'recurrence'->>'expires_at')::timestamptz>clock_timestamp()) "
                "AND o.status IN ('DISPATCHING','RUNNING','COMPLETED')))",
                (scope, key, key, key, key),
            )
        ).fetchone()
        if permit is None:
            raise unavailable()
    return row


def storage_record(row: dict[str, Any]) -> ResearchStorageRecord:
    return ResearchStorageRecord(
        admission=ResearchAdmission.model_validate(row["admission"]),
        created_at=row["created_at"],
        expires_at=row["expires_at"],
        published_at=row["published_at"],
    )


class PostgresResearchRepository:
    """Private persistence boundary. The future application must authorize admission/read."""

    def __init__(self, database: Database) -> None:
        self.database = database

    async def admit(
        self, principal: Principal, command: ResearchAdmission
    ) -> ResearchStorageRecord:
        command = ResearchAdmission.model_validate_json(command.model_dump_json())
        async with self.database.transaction() as cx:
            return await self.admit_in_transaction(cx, principal, command)

    async def admit_in_transaction(
        self, cx: Connection, principal: Principal, command: ResearchAdmission
    ) -> ResearchStorageRecord:
        command = ResearchAdmission.model_validate_json(command.model_dump_json())
        scope = owner_scope(principal)
        digest = fingerprint(command.model_dump(mode="json"))
        tracking = await (
            await cx.execute(
                "SELECT record FROM pii.tracking WHERE owner_scope=%s AND id=%s "
                "AND removed_at IS NULL FOR UPDATE",
                (scope, command.tracking_ref),
            )
        ).fetchone()
        if tracking is None:
            raise unavailable()
        prior = await (
            await cx.execute(
                "SELECT * FROM pii.research_runs WHERE owner_scope=%s "
                "AND tracking_ref=%s AND idempotency_key=%s",
                (scope, command.tracking_ref, command.idempotency_key),
            )
        ).fetchone()
        if prior is not None:
            if prior["fingerprint"] != digest:
                original = ResearchAdmission.model_validate(prior["admission"])
                if not (
                    original.source_binding is not None
                    and command.source_binding is not None
                    and original.source_binding.mode == command.source_binding.mode
                    and original.source_binding.version == command.source_binding.version
                    and command.model_copy(update={"source_binding": original.source_binding})
                    == original
                ):
                    raise fail(ErrorCategory.CONCURRENCY_CONFLICT, "IDEMPOTENCY_CONFLICT")
                # The release is server-resolved. Concurrent identical commands
                # recover the first committed pin, never today's active pointer.
            return storage_record(await locked_run(cx, scope, command.run_ref))
        if command.source_binding is not None:
            latest = await latest_research_launch(
                cx, scope, command.tracking_ref, on_demand_only=True
            )
            if (
                command.previous_run != (latest["run_ref"] if latest else None)
                or latest
                and latest["status"] not in {"COMPLETED", "FAILED", "CANCELLED"}
            ):
                raise fail(ErrorCategory.CONCURRENCY_CONFLICT, "RESEARCH_PREDECESSOR_DIFFERS")
        record = tracking["record"]
        focused = command.focused_scope_ref is not None
        if focused:
            binding = await (
                await cx.execute(
                    "SELECT 1 FROM pii.focused_research_bindings WHERE owner_scope=%s "
                    "AND run_ref=%s AND scope_fingerprint=%s "
                    "AND pii.focused_binding_live(owner_scope,run_ref)",
                    (scope, command.run_ref, command.focused_scope_fingerprint),
                )
            ).fetchone()
            if binding is None:
                raise unavailable()
        if not focused and (
            record["state"] != "saved"
            or record.get("canonical_ref") != command.intent.canonical_ref
            or record.get("canonical_version") != command.intent.canonical_version
            or record["edit_token"] != command.expected_edit_token
        ):
            raise unavailable()
        if await (
            await cx.execute(
                "SELECT 1 FROM pii.research_runs WHERE owner_scope=%s AND run_ref=%s",
                (scope, command.run_ref),
            )
        ).fetchone():
            raise fail(ErrorCategory.CONCURRENCY_CONFLICT, "RESEARCH_IDENTITY_CONFLICT")
        row = await (
            await cx.execute(
                "INSERT INTO pii.research_runs(owner_scope,run_ref,tracking_ref,"
                "conversation_id,"
                "canonical_ref,canonical_version,edit_token,runtime_run_ref,idempotency_key,"
                "fingerprint,admission) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING *",
                (
                    scope,
                    command.run_ref,
                    command.tracking_ref,
                    record["start"]["input"]["conversation_id"],
                    command.intent.canonical_ref,
                    command.intent.canonical_version,
                    command.expected_edit_token,
                    command.runtime_run_ref,
                    command.idempotency_key,
                    digest,
                    Jsonb(command.model_dump(mode="json")),
                ),
            )
        ).fetchone()
        assert row is not None
        return storage_record(row)

    async def store_observation(
        self, principal: Principal, run_ref: str, observation: SourceObservation
    ) -> None:
        observation = SourceObservation.model_validate_json(observation.model_dump_json())
        scope = owner_scope(principal)
        digest = fingerprint(observation.model_dump(mode="json"))
        async with self.database.transaction() as cx:
            row = await locked_run(cx, scope, run_ref)
            prior = await (
                await cx.execute(
                    "SELECT fingerprint FROM pii.research_observations "
                    "WHERE owner_scope=%s AND run_ref=%s AND observation_ref=%s",
                    (scope, run_ref, observation.observation_ref),
                )
            ).fetchone()
            if prior is not None:
                if prior["fingerprint"] != digest:
                    raise fail(ErrorCategory.CONCURRENCY_CONFLICT, "IDEMPOTENCY_CONFLICT")
                return
            if row["published_at"] is not None:
                raise fail(ErrorCategory.INVALID_OPERATION, "RESEARCH_ALREADY_PUBLISHED")
            await cx.execute(
                "INSERT INTO pii.research_observations VALUES (%s,%s,%s,%s,%s)",
                (
                    scope,
                    run_ref,
                    observation.observation_ref,
                    digest,
                    Jsonb(observation.model_dump(mode="json")),
                ),
            )

    async def publish(
        self, principal: Principal, run_ref: str, publication: ResearchPublication
    ) -> None:
        publication = ResearchPublication.model_validate_json(publication.model_dump_json())
        scope = owner_scope(principal)
        digest = fingerprint(publication.model_dump(mode="json"))
        async with self.database.transaction() as cx:
            row = await locked_run(cx, scope, run_ref)
            admission = ResearchAdmission.model_validate(row["admission"])
            if (
                publication.outcome.run_ref != run_ref
                or publication.outcome.intent != admission.intent
            ):
                raise fail(ErrorCategory.INVALID_OPERATION, "RESEARCH_LINEAGE_MISMATCH")
            sources = await (
                await cx.execute(
                    "SELECT body FROM pii.research_observations WHERE owner_scope=%s "
                    "AND run_ref=%s ORDER BY observation_ref",
                    (scope, run_ref),
                )
            ).fetchall()
            validate_briefing_references(
                publication.briefing,
                publication.outcome,
                publication.assessments,
                tuple(SourceObservation.model_validate(item["body"]) for item in sources),
            )
            if row["published_at"] is not None:
                if row["publication_fingerprint"] != digest:
                    raise fail(ErrorCategory.CONCURRENCY_CONFLICT, "IDEMPOTENCY_CONFLICT")
                return
            await cx.execute(
                "INSERT INTO pii.research_publications VALUES (%s,%s,%s)",
                (scope, run_ref, Jsonb(publication.model_dump(mode="json"))),
            )
            await cx.execute(
                "UPDATE pii.research_runs SET published_at=now(),publication_fingerprint=%s "
                "WHERE owner_scope=%s AND run_ref=%s",
                (digest, scope, run_ref),
            )

    async def get(self, principal: Principal, run_ref: str) -> ResearchPublication | None:
        scope = owner_scope(principal)
        try:
            async with self.database.transaction() as cx:
                await retained_run(cx, scope, run_ref)
                row = await (
                    await cx.execute(
                        "SELECT body FROM pii.research_publications "
                        "WHERE owner_scope=%s AND run_ref=%s",
                        (scope, run_ref),
                    )
                ).fetchone()
                return ResearchPublication.model_validate(row["body"]) if row else None
        except PortError as error:
            if error.error.code == "RESEARCH_UNAVAILABLE":
                return None
            raise

    async def require_live(
        self, principal: Principal, run_ref: str, runtime_run_ref: str
    ) -> ResearchStorageRecord:
        async with self.database.transaction() as cx:
            row = await locked_run(cx, owner_scope(principal), run_ref)
            if row["runtime_run_ref"] != runtime_run_ref:
                raise unavailable()
            if row["published_at"] is not None:
                raise fail(ErrorCategory.INVALID_OPERATION, "RESEARCH_ALREADY_PUBLISHED")
            return storage_record(row)


class PostgresResearchRetention:
    """Uses the verified existing eligibility action, never a proposed research grant.

    The DB role must have explicit EXECUTE. Active Runtime work is reported pending;
    cancellation/reconciliation belongs to Runtime and the future application.
    """

    def __init__(self, database: Database, authorization: AuthorizationPort) -> None:
        self.database, self.authorization = database, authorization

    async def expire(self, principal: Principal, operation_ref: str) -> tuple[int, int]:
        if not operation_ref.strip() or len(operation_ref) > 256:
            raise ValueError("bounded operation reference required")
        decision = await self.authorization.authorize(
            AuthorizationRequest(
                principal=principal, action="pii.evidence.expire", resource_ref="evidence:owner"
            )
        )
        if not decision.allowed:
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "RESEARCH_RETENTION_DENIED")
        async with self.database.transaction() as cx:
            row = await (
                await cx.execute(
                    "SELECT * FROM pii.purge_research_artifacts(%s,%s)",
                    (owner_scope(principal), operation_ref),
                )
            ).fetchone()
            assert row is not None
            return row["purged_count"], row["pending_count"]
