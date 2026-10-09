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
from pib.runtime.models import StartRequest
from pib.runtime.policy import fail, fingerprint

Connection = AsyncConnection[dict[str, Any]]


def unavailable() -> PortError:
    return fail(ErrorCategory.INVALID_OPERATION, "RESEARCH_UNAVAILABLE")


async def locked_run(cx: Connection, scope: str, run_ref: str) -> dict[str, Any]:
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
    record = tracking["record"]
    if (
        record["state"] != "saved"
        or record["canonical_ref"] != row["canonical_ref"]
        or record["canonical_version"] != row["canonical_version"]
        or record["edit_token"] != row["edit_token"]
    ):
        raise unavailable()
    return row


def storage_record(row: dict[str, Any]) -> ResearchStorageRecord:
    return ResearchStorageRecord(
        admission=ResearchAdmission.model_validate(row["admission"]),
        created_at=row["created_at"],
        expires_at=row["expires_at"],
        published_at=row["published_at"],
        revoked_at=row["revoked_at"],
    )


class PostgresResearchRepository:
    """Private persistence boundary. The future application must authorize admission/read."""

    def __init__(self, database: Database) -> None:
        self.database = database

    async def latest(self, principal: Principal, tracking_ref: str) -> ResearchStorageRecord | None:
        async with self.database.transaction() as cx:
            row = await (
                await cx.execute(
                    "SELECT r.run_ref FROM pii.research_runs r JOIN pii.tracking t "
                    "ON t.owner_scope=r.owner_scope AND t.id=r.tracking_ref "
                    "WHERE r.owner_scope=%s AND r.tracking_ref=%s AND t.removed_at IS NULL "
                    "AND r.canonical_ref=t.record->>'canonical_ref' "
                    "AND r.canonical_version=(t.record->>'canonical_version')::integer "
                    "AND r.edit_token=t.record->>'edit_token' ORDER BY r.created_at DESC LIMIT 1",
                    (owner_scope(principal), tracking_ref),
                )
            ).fetchone()
        return await self.record(principal, row["run_ref"]) if row else None

    async def record(self, principal: Principal, run_ref: str) -> ResearchStorageRecord | None:
        async with self.database.transaction() as cx:
            row = await (
                await cx.execute(
                    "SELECT r.*,t.record AS tracking, r.expires_at>clock_timestamp() AS live "
                    "FROM pii.research_runs r JOIN pii.tracking t "
                    "ON t.owner_scope=r.owner_scope AND t.id=r.tracking_ref "
                    "WHERE r.owner_scope=%s AND r.run_ref=%s AND t.removed_at IS NULL",
                    (owner_scope(principal), run_ref),
                )
            ).fetchone()
            if row is None:
                return None
            t = row["tracking"]
            availability = (
                "superseded"
                if t["edit_token"] != row["edit_token"]
                or t.get("canonical_ref") != row["canonical_ref"]
                or t.get("canonical_version") != row["canonical_version"]
                or t["state"] != "saved"
                else "expired"
                if not row["live"]
                else "cancelled"
                if row["revoked_at"]
                else "live"
            )
            return ResearchStorageRecord.model_validate(
                {
                    **storage_record(row).model_dump(),
                    "availability": availability,
                }
            )

    async def save_start(self, principal: Principal, request: StartRequest) -> StartRequest:
        request = StartRequest.model_validate_json(request.model_dump_json())
        if request.principal != principal:
            raise unavailable()
        run_ref = request.input.get("research_run_ref")
        if not isinstance(run_ref, str):
            raise unavailable()
        scope, digest = owner_scope(principal), fingerprint(request.model_dump(mode="json"))
        async with self.database.transaction() as cx:
            row = await locked_run(cx, scope, run_ref)
            if request.agent_run_id != row["runtime_run_ref"]:
                raise unavailable()
            prior = await (
                await cx.execute(
                    "SELECT fingerprint,body FROM pii.research_start_commands "
                    "WHERE owner_scope=%s AND run_ref=%s",
                    (scope, run_ref),
                )
            ).fetchone()
            if prior:
                if digest != prior["fingerprint"]:
                    raise fail(ErrorCategory.CONCURRENCY_CONFLICT, "IDEMPOTENCY_CONFLICT")
                return StartRequest.model_validate(prior["body"])
            await cx.execute(
                "INSERT INTO pii.research_start_commands VALUES (%s,%s,%s,%s)",
                (scope, run_ref, digest, Jsonb(request.model_dump(mode="json"))),
            )
            return request

    async def start_command(self, principal: Principal, run_ref: str) -> StartRequest | None:
        async with self.database.transaction() as cx:
            await locked_run(cx, owner_scope(principal), run_ref)
            row = await (
                await cx.execute(
                    "SELECT body FROM pii.research_start_commands "
                    "WHERE owner_scope=%s AND run_ref=%s",
                    (owner_scope(principal), run_ref),
                )
            ).fetchone()
            return StartRequest.model_validate(row["body"]) if row else None

    async def cancel(self, principal: Principal, run_ref: str) -> None:
        scope = owner_scope(principal)
        async with self.database.transaction() as cx:
            # Lock in the same order as edit, publication and controlled retention.
            row = await (
                await cx.execute(
                    "SELECT tracking_ref FROM pii.research_runs "
                    "WHERE owner_scope=%s AND run_ref=%s",
                    (scope, run_ref),
                )
            ).fetchone()
            if row is None:
                raise unavailable()
            await cx.execute(
                "SELECT id FROM pii.tracking WHERE owner_scope=%s AND id=%s FOR UPDATE",
                (scope, row["tracking_ref"]),
            )
            await cx.execute(
                "UPDATE pii.research_runs SET revoked_at=coalesce(revoked_at,now()) "
                "WHERE owner_scope=%s AND run_ref=%s",
                (scope, run_ref),
            )
            await cx.execute(
                "INSERT INTO pii.retention_run_revocations(owner_scope,run_id) "
                "SELECT owner_scope,runtime_run_ref FROM pii.research_runs "
                "WHERE owner_scope=%s AND run_ref=%s ON CONFLICT DO NOTHING",
                (scope, run_ref),
            )

    async def observations(
        self, principal: Principal, run_ref: str
    ) -> tuple[SourceObservation, ...]:
        async with self.database.transaction() as cx:
            await locked_run(cx, owner_scope(principal), run_ref)
            rows = await (
                await cx.execute(
                    "SELECT body FROM pii.research_observations "
                    "WHERE owner_scope=%s AND run_ref=%s "
                    "ORDER BY observation_ref LIMIT 601",
                    (owner_scope(principal), run_ref),
                )
            ).fetchall()
            if len(rows) > 600:
                raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "RESEARCH_OBSERVATION_LIMIT")
            return tuple(SourceObservation.model_validate(row["body"]) for row in rows)

    async def admit(
        self, principal: Principal, command: ResearchAdmission
    ) -> ResearchStorageRecord:
        command = ResearchAdmission.model_validate_json(command.model_dump_json())
        scope = owner_scope(principal)
        digest = fingerprint(command.model_dump(mode="json"))
        async with self.database.transaction() as cx:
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
                    raise fail(ErrorCategory.CONCURRENCY_CONFLICT, "IDEMPOTENCY_CONFLICT")
                return storage_record(await locked_run(cx, scope, command.run_ref))
            record = tracking["record"]
            if (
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
                await locked_run(cx, scope, run_ref)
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
