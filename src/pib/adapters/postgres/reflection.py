"""Incremental, reference-only reservation for an existing learning Runtime."""

from datetime import timedelta

from psycopg.types.json import Jsonb

from pib.adapters.postgres.database import Database, owner_scope
from pib.adapters.postgres.user_knowledge import PostgresUserKnowledgeRepository
from pib.core.errors import ErrorCategory
from pib.core.types import VersionEnvelope
from pib.identity.models import Principal
from pib.runtime.models import ResourceLimits, StartRequest
from pib.runtime.policy import fail, fingerprint


class PostgresReflection:
    def __init__(self, database: Database) -> None:
        self.database = database
        self.knowledge = PostgresUserKnowledgeRepository(database)

    async def reserve(
        self,
        principal: Principal,
        versions: VersionEnvelope,
        limits: ResourceLimits,
        *,
        early: bool = False,
        interval: timedelta = timedelta(days=1),
        max_evidence: int = 20,
        max_excerpt_bytes: int = 32000,
    ) -> tuple[str, StartRequest | None]:
        if (
            interval.total_seconds() <= 0
            or not 1 <= max_evidence <= 100
            or not 1 <= max_excerpt_bytes <= 64000
        ):
            raise ValueError("Bounded positive reflection configuration required")
        scope = self.knowledge._scope(principal)
        async with self.database.transaction() as cx:
            # Same ordering as evidence admission / deletion / Runtime admission.
            await cx.execute(
                "SELECT pg_advisory_xact_lock(hashtextextended(%s,0))", (scope[1] + ":retention",)
            )
            generation = await self.knowledge._lock_generation(cx, scope)
            controls = await (
                await cx.execute(
                    "SELECT learning_enabled FROM pii.user_knowledge_controls "
                    "WHERE tenant_scope=%s AND owner_scope=%s",
                    scope,
                )
            ).fetchone()
            if not controls or not controls["learning_enabled"]:
                return "DISABLED", None
            previous = await (
                await cx.execute(
                    "SELECT d.*,r.status,r.updated_at,r.record->'working_state'->>'outcome' AS "
                    "outcome "
                    "FROM pii.reflection_dispatches d LEFT JOIN pii.runs r "
                    "ON r.owner_scope=d.owner_scope AND r.run_id=d.request->>'agent_run_id' "
                    "WHERE d.owner_scope=%s",
                    (scope[1],),
                )
            ).fetchone()
            if previous:
                if previous["status"] in {"CREATED", "RUNNING", "WAITING_FOR_USER"}:
                    return "PENDING", None  # Runtime outbox/worker owns recovery.
                if previous["status"] is None and previous["generation"] == generation:
                    return "RESERVED", StartRequest.model_validate(previous["request"])
                if previous["generation"] == generation and (
                    previous["status"] in {"FAILED", "CANCELLED"}
                    or previous["outcome"] not in {"COMMITTED", "NO_CHANGE", "FIDELITY_REJECTED"}
                ):
                    return "REVIEW_REQUIRED", None  # No automatic paid retry of a failed batch.
                if previous["updated_at"] is not None and not early:
                    due = await (
                        await cx.execute(
                            "SELECT now() >= %s + %s AS due", (previous["updated_at"], interval)
                        )
                    ).fetchone()
                    assert due is not None
                    if not due["due"]:
                        return "NOT_DUE", None
            checkpoint = await (
                await cx.execute(
                    "SELECT cursor_ref FROM pii.reflection_checkpoints WHERE owner_scope=%s",
                    (scope[1],),
                )
            ).fetchone()
            cursor = str(checkpoint["cursor_ref"]) if checkpoint else None
            if cursor is None:
                after = 0
            else:
                prefix, _, number = cursor.partition(":")
                if prefix != "reflection-v1" or not number.isdecimal() or len(number) > 19:
                    raise fail(ErrorCategory.INVALID_OPERATION, "REFLECTION_CURSOR_UNSUPPORTED")
                after = int(number)
                if after > 9223372036854775807:
                    raise fail(ErrorCategory.INVALID_OPERATION, "REFLECTION_CURSOR_UNSUPPORTED")
            rows = await (
                await cx.execute(
                    "SELECT e.evidence_ref,e.admission_order,octet_length(e.sanitized_excerpt) "
                    "AS bytes "
                    "FROM pii.learning_evidence e JOIN pii.learning_evidence_admission a "
                    "USING(owner_scope,evidence_ref) "
                    "WHERE e.owner_scope=%s AND e.admission_order>%s AND NOT a.revoked AND "
                    "e.expires_at>clock_timestamp() "
                    "AND pii.learning_origin_live(e.owner_scope,e.evidence_ref) "
                    "ORDER BY e.admission_order LIMIT %s",
                    (scope[1], after, max_evidence),
                )
            ).fetchall()
            if not rows:
                return "EMPTY", None
            selected, size = [], 0
            for row in rows:
                if size + row["bytes"] > max_excerpt_bytes:
                    break
                selected.append(row)
                size += row["bytes"]
            if not selected:
                return "CONTEXT_LIMIT", None
            next_cursor = "reflection-v1:" + str(selected[-1]["admission_order"])
            identity = "reflection:" + fingerprint(
                [scope[1], generation, cursor, next_cursor, versions.model_dump()]
            )
            now = await (await cx.execute("SELECT now() AS time")).fetchone()
            assert now is not None
            request = StartRequest(
                agent_run_id=identity,
                principal=principal,
                agent_definition="knowledge-learning-v0.1",
                idempotency_key="reflection",
                versions=versions,
                limits=limits,
                input={
                    "event_ref": identity,
                    "evidence_refs": [r["evidence_ref"] for r in selected],
                    "mode": "REFLECTIVE",
                    "expected_generation": generation,
                    "cursor_ref": next_cursor,
                    "reflection_checkpoint_ref": cursor,
                    "reflection_as_of": now["time"].isoformat(),
                },
            )
            await cx.execute(
                "INSERT INTO pii.reflection_dispatches(owner_scope,request,generation) VALUES "
                "(%s,%s,%s) "
                "ON CONFLICT(owner_scope) DO UPDATE SET request=EXCLUDED.request,"
                "generation=EXCLUDED.generation,reserved_at=now()",
                (owner_scope(principal), Jsonb(request.model_dump(mode="json")), generation),
            )
            return "RESERVED", request
