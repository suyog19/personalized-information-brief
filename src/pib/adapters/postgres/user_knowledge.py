"""Owner-scoped transactional PostgreSQL user-knowledge adapter.

Semantic learning, consent acquisition and privacy screening belong to trusted
application services, not this storage adapter.
"""

import hashlib
import json
from dataclasses import asdict
from typing import Any

import psycopg
from psycopg.types.json import Jsonb

from pib.adapters.postgres.capabilities import require_feedback_learning
from pib.adapters.postgres.database import Database, owner_scope
from pib.adapters.postgres.trace_erasure import erase_owner_traces
from pib.identity.models import Principal
from pib.memory.knowledge_changes import KnowledgeChange, apply_changes
from pib.memory.user_knowledge import (
    KnowledgeConflict,
    KnowledgeControls,
    KnowledgeDenied,
    Narrative,
)
from pib.runtime.policy import fingerprint


class PostgresUserKnowledgeRepository:
    def __init__(
        self,
        database: Database,
        runtime_run_id: str | None = None,
        admitted_evidence_refs: tuple[str, ...] = (),
    ) -> None:
        self.database = database
        self.runtime_run_id = runtime_run_id
        self.admitted_evidence_refs = admitted_evidence_refs

    @staticmethod
    def _scope(principal: Principal) -> tuple[str, str]:
        # Use the repository's established owner fingerprint; tenant tag
        # distinguishes absent tenant from any user-supplied tenant string.
        return (principal.tenant_id or "", owner_scope(principal))

    async def _lock_generation(
        self, connection: psycopg.AsyncConnection[dict[str, Any]], scope: tuple[str, str]
    ) -> int:
        await connection.execute(
            "INSERT INTO pii.user_knowledge_generations(tenant_scope,owner_scope) "
            "VALUES (%s,%s) ON CONFLICT DO NOTHING",
            scope,
        )
        row = await (
            await connection.execute(
                "SELECT generation FROM pii.user_knowledge_generations "
                "WHERE tenant_scope=%s AND owner_scope=%s FOR UPDATE",
                scope,
            )
        ).fetchone()
        assert row is not None
        return int(row["generation"])

    async def _owner_mutation(
        self,
        cx: psycopg.AsyncConnection[dict[str, Any]],
        scope: tuple[str, str],
        generation: int,
        expected: int | None,
        key: str | None,
        payload: list[object],
    ) -> bool:
        """Reuse content-free management receipts; CAS and mutation are atomic."""
        if expected is None and key is None:
            return False  # Existing trusted internal callers.
        if expected is None or not key:
            raise ValueError("Generation and idempotency key required together")
        identity = "owner:" + fingerprint(key)
        digest = fingerprint([payload, expected])
        previous = await (
            await cx.execute(
                "SELECT fingerprint FROM pii.user_knowledge_management WHERE "
                "tenant_scope=%s AND owner_scope=%s AND idempotency_key=%s",
                (*scope, identity),
            )
        ).fetchone()
        if previous:
            if previous["fingerprint"] != digest:
                raise KnowledgeConflict("Owner operation idempotency conflict")
            return True
        if generation != expected:
            raise KnowledgeConflict("Stale knowledge generation")
        await cx.execute(
            "INSERT INTO pii.user_knowledge_management VALUES (%s,%s,%s,%s,%s)",
            (*scope, identity, digest, generation + 1),
        )
        return False

    async def controls(self, principal: Principal) -> KnowledgeControls:
        scope = self._scope(principal)
        async with self.database.transaction() as cx:
            row = await (
                await cx.execute(
                    "SELECT learning_enabled,personalization_enabled,revision "
                    "FROM pii.user_knowledge_controls WHERE tenant_scope=%s AND owner_scope=%s",
                    scope,
                )
            ).fetchone()
        if row is None:
            return KnowledgeControls()
        return KnowledgeControls(
            row["learning_enabled"], row["personalization_enabled"], row["revision"]
        )

    async def set_controls(
        self,
        principal: Principal,
        *,
        learning: bool,
        personalization: bool,
        expected_generation: int | None = None,
        idempotency_key: str | None = None,
    ) -> KnowledgeControls:
        scope = self._scope(principal)
        async with self.database.transaction() as cx:
            generation = await self._lock_generation(cx, scope)
            if await self._owner_mutation(
                cx,
                scope,
                generation,
                expected_generation,
                idempotency_key,
                ["controls", learning, personalization],
            ):
                return await self.controls(principal)
            await cx.execute(
                "UPDATE pii.user_knowledge_generations SET principal=%s "
                "WHERE tenant_scope=%s AND owner_scope=%s",
                (Jsonb(principal.model_dump(mode="json")), *scope),
            )
            row = await (
                await cx.execute(
                    "INSERT INTO pii.user_knowledge_controls "
                    "(tenant_scope,owner_scope,learning_enabled,personalization_enabled,revision) "
                    "VALUES (%s,%s,%s,%s,1) "
                    "ON CONFLICT (tenant_scope,owner_scope) DO UPDATE SET "
                    "learning_enabled=EXCLUDED.learning_enabled,"
                    "personalization_enabled=EXCLUDED.personalization_enabled,"
                    "trace_withdrawal_epoch=pii.user_knowledge_controls.trace_withdrawal_epoch+"
                    "CASE WHEN (pii.user_knowledge_controls.learning_enabled AND NOT "
                    "EXCLUDED.learning_enabled) "
                    "OR (pii.user_knowledge_controls.personalization_enabled AND NOT "
                    "EXCLUDED.personalization_enabled) "
                    "THEN 1 ELSE 0 END,"
                    "revision=pii.user_knowledge_controls.revision+1,updated_at=now() "
                    "RETURNING revision",
                    (*scope, learning, personalization),
                )
            ).fetchone()
            await cx.execute(
                "UPDATE pii.user_knowledge_generations SET generation=%s "
                "WHERE tenant_scope=%s AND owner_scope=%s",
                (generation + 1, *scope),
            )
        assert row is not None
        return KnowledgeControls(learning, personalization, int(row["revision"]))

    async def generation(self, principal: Principal) -> int:
        scope = self._scope(principal)
        async with self.database.transaction() as cx:
            row = await (
                await cx.execute(
                    "SELECT generation FROM pii.user_knowledge_generations "
                    "WHERE tenant_scope=%s AND owner_scope=%s",
                    scope,
                )
            ).fetchone()
        return int(row["generation"]) if row else 0

    async def list_active(
        self, principal: Principal, *, for_personalization: bool = False
    ) -> tuple[Narrative, ...]:
        scope = self._scope(principal)
        async with self.database.transaction() as cx:
            if for_personalization:
                row = await (
                    await cx.execute(
                        "SELECT personalization_enabled FROM pii.user_knowledge_controls "
                        "WHERE tenant_scope=%s AND owner_scope=%s",
                        scope,
                    )
                ).fetchone()
                if not row or not row["personalization_enabled"]:
                    return ()
            records = await (
                await cx.execute(
                    "SELECT narrative_id,version,prose,basis,applicability,evidence_refs "
                    "FROM pii.user_knowledge_narratives "
                    "WHERE tenant_scope=%s AND owner_scope=%s ORDER BY narrative_id",
                    scope,
                )
            ).fetchall()
            for record in records:
                invalid = await (
                    await cx.execute(
                        "SELECT 1 FROM pii.feedback_learning_evidence f "
                        "WHERE f.owner_scope=%s AND f.evidence_ref=ANY(%s) "
                        "AND NOT pii.feedback_context_live(f.owner_scope,f.feedback_ref) LIMIT 1",
                        (scope[1], list(record["evidence_refs"])),
                    )
                ).fetchone()
                if invalid:
                    raise KnowledgeDenied("Knowledge source no longer accessible")
        return tuple(
            Narrative(
                r["narrative_id"],
                int(r["version"]),
                r["prose"],
                r["basis"],
                r["applicability"],
                tuple(r["evidence_refs"]),
            )
            for r in records
        )

    async def commit(
        self,
        principal: Principal,
        *,
        narrative_id: str,
        prose: str,
        expected_version: int | None,
        idempotency_key: str,
        basis: str = "EXPLICIT",
        expected_generation: int | None = None,
    ) -> Narrative:
        if not narrative_id.strip() or not prose.strip() or not idempotency_key.strip():
            raise ValueError("Narrative ID, prose and idempotency key required")
        if basis not in {"EXPLICIT", "OBSERVED", "INFERRED", "MIXED"}:
            raise ValueError("Unsupported basis")
        scope = self._scope(principal)
        fingerprint = hashlib.sha256(
            json.dumps(
                [narrative_id, prose, expected_version, basis, expected_generation],
                ensure_ascii=False,
                separators=(",", ":"),
            ).encode()
        ).hexdigest()
        async with self.database.transaction() as cx:
            generation = await self._lock_generation(cx, scope)
            control = await (
                await cx.execute(
                    "SELECT learning_enabled FROM pii.user_knowledge_controls "
                    "WHERE tenant_scope=%s AND owner_scope=%s",
                    scope,
                )
            ).fetchone()
            if not control or not control["learning_enabled"]:
                raise KnowledgeDenied("Learning consent unavailable")
            previous = await (
                await cx.execute(
                    "SELECT request_fingerprint,result_narrative_id,result_version "
                    "FROM pii.user_knowledge_operations WHERE tenant_scope=%s AND owner_scope=%s "
                    "AND idempotency_key=%s",
                    (*scope, idempotency_key),
                )
            ).fetchone()
            if previous:
                if previous["request_fingerprint"] != fingerprint:
                    raise KnowledgeConflict("Idempotency conflict")
                item = await (
                    await cx.execute(
                        "SELECT narrative_id,version,prose,basis FROM "
                        "pii.user_knowledge_narratives "
                        "WHERE tenant_scope=%s AND owner_scope=%s AND narrative_id=%s",
                        (*scope, previous["result_narrative_id"]),
                    )
                ).fetchone()
                if item is None or item["version"] != previous["result_version"]:
                    raise KnowledgeConflict("Receipt no longer current")
                return Narrative(
                    item["narrative_id"], item["version"], item["prose"], item["basis"]
                )
            if expected_generation is not None and expected_generation != generation:
                raise KnowledgeConflict("Stale knowledge generation")
            deleted = await (
                await cx.execute(
                    "SELECT 1 FROM pii.user_knowledge_deleted WHERE tenant_scope=%s "
                    "AND owner_scope=%s AND narrative_id=%s",
                    (*scope, narrative_id),
                )
            ).fetchone()
            if deleted:
                raise KnowledgeConflict("Deleted narrative identity")
            current = await (
                await cx.execute(
                    "SELECT version FROM pii.user_knowledge_narratives "
                    "WHERE tenant_scope=%s AND owner_scope=%s AND narrative_id=%s",
                    (*scope, narrative_id),
                )
            ).fetchone()
            if (int(current["version"]) if current else None) != expected_version:
                raise KnowledgeConflict("Stale narrative version")
            version = (expected_version or 0) + 1
            if current is not None:
                await cx.execute(
                    "INSERT INTO pii.user_knowledge_history "
                    "(tenant_scope,owner_scope,narrative_id,version,body) "
                    "SELECT tenant_scope,owner_scope,narrative_id,version,jsonb_build_object("
                    "'id',narrative_id,'version',version,'prose',prose,'basis',basis,"
                    "'applicability',applicability,'evidence_refs',evidence_refs,"
                    "'lifecycle','ACTIVE') "
                    "FROM pii.user_knowledge_narratives WHERE tenant_scope=%s AND owner_scope=%s "
                    "AND narrative_id=%s",
                    (*scope, narrative_id),
                )
            await cx.execute(
                "INSERT INTO pii.user_knowledge_narratives "
                "(tenant_scope,owner_scope,narrative_id,version,prose,basis) "
                "VALUES (%s,%s,%s,%s,%s,%s) "
                "ON CONFLICT (tenant_scope,owner_scope,narrative_id) DO UPDATE SET "
                "version=EXCLUDED.version,prose=EXCLUDED.prose,"
                "basis=EXCLUDED.basis,updated_at=now()",
                (*scope, narrative_id, version, prose, basis),
            )
            await cx.execute(
                "INSERT INTO pii.user_knowledge_operations "
                "(tenant_scope,owner_scope,idempotency_key,request_fingerprint,"
                "result_narrative_id,result_version) "
                "VALUES (%s,%s,%s,%s,%s,%s)",
                (*scope, idempotency_key, fingerprint, narrative_id, version),
            )
            await cx.execute(
                "UPDATE pii.user_knowledge_generations SET generation=%s "
                "WHERE tenant_scope=%s AND owner_scope=%s",
                (generation + 1, *scope),
            )
            return Narrative(narrative_id, version, prose, basis)

    async def delete(
        self,
        principal: Principal,
        narrative_id: str,
        *,
        expected_generation: int | None = None,
        idempotency_key: str | None = None,
    ) -> bool:
        scope = self._scope(principal)
        async with self.database.transaction() as cx:
            generation = await self._lock_generation(cx, scope)
            if await self._owner_mutation(
                cx,
                scope,
                generation,
                expected_generation,
                idempotency_key,
                ["delete", narrative_id],
            ):
                return False
            await erase_owner_traces(cx, scope[1])
            await cx.execute(
                "UPDATE pii.user_knowledge_generations SET evidence_cutoff=now() "
                "WHERE tenant_scope=%s AND owner_scope=%s",
                scope,
            )
            await cx.execute(
                "INSERT INTO pii.user_knowledge_deleted VALUES (%s,%s,%s) ON CONFLICT DO NOTHING",
                (*scope, narrative_id),
            )
            await cx.execute(
                "UPDATE pii.learning_evidence_admission SET revoked=true WHERE owner_scope=%s",
                (scope[1],),
            )
            await cx.execute(
                "DELETE FROM pii.user_knowledge_history WHERE tenant_scope=%s AND "
                "owner_scope=%s AND narrative_id=%s",
                (*scope, narrative_id),
            )
            await cx.execute(
                "DELETE FROM pii.user_knowledge_batches WHERE tenant_scope=%s AND owner_scope=%s",
                scope,
            )
            result = await (
                await cx.execute(
                    "DELETE FROM pii.user_knowledge_narratives "
                    "WHERE tenant_scope=%s AND owner_scope=%s AND narrative_id=%s "
                    "RETURNING narrative_id",
                    (*scope, narrative_id),
                )
            ).fetchone()
            await cx.execute(
                "DELETE FROM pii.user_knowledge_operations "
                "WHERE tenant_scope=%s AND owner_scope=%s AND result_narrative_id=%s",
                (*scope, narrative_id),
            )
            await cx.execute(
                "UPDATE pii.user_knowledge_generations SET generation=%s,"
                "trace_erasure_generation=trace_erasure_generation+1 "
                "WHERE tenant_scope=%s AND owner_scope=%s",
                (generation + 1, *scope),
            )
            return result is not None

    async def clear_all(
        self,
        principal: Principal,
        *,
        expected_generation: int | None = None,
        idempotency_key: str | None = None,
    ) -> None:
        scope = self._scope(principal)
        async with self.database.transaction() as cx:
            generation = await self._lock_generation(cx, scope)
            if await self._owner_mutation(
                cx, scope, generation, expected_generation, idempotency_key, ["clear"]
            ):
                return
            await erase_owner_traces(cx, scope[1])
            await cx.execute(
                "UPDATE pii.user_knowledge_generations SET evidence_cutoff=now() "
                "WHERE tenant_scope=%s AND owner_scope=%s",
                scope,
            )
            await cx.execute(
                "UPDATE pii.learning_evidence_admission SET revoked=true WHERE owner_scope=%s",
                (scope[1],),
            )
            await cx.execute(
                "INSERT INTO pii.user_knowledge_deleted SELECT "
                "tenant_scope,owner_scope,narrative_id "
                "FROM pii.user_knowledge_narratives WHERE tenant_scope=%s AND "
                "owner_scope=%s ON CONFLICT DO NOTHING",
                scope,
            )
            await cx.execute(
                "INSERT INTO pii.user_knowledge_deleted SELECT "
                "tenant_scope,owner_scope,narrative_id "
                "FROM pii.user_knowledge_history WHERE tenant_scope=%s AND "
                "owner_scope=%s ON CONFLICT DO NOTHING",
                scope,
            )
            await cx.execute(
                "DELETE FROM pii.user_knowledge_history WHERE tenant_scope=%s AND owner_scope=%s",
                scope,
            )
            await cx.execute(
                "DELETE FROM pii.user_knowledge_batches WHERE tenant_scope=%s AND owner_scope=%s",
                scope,
            )
            await cx.execute(
                "DELETE FROM pii.user_knowledge_narratives "
                "WHERE tenant_scope=%s AND owner_scope=%s",
                scope,
            )
            await cx.execute(
                "DELETE FROM pii.user_knowledge_operations "
                "WHERE tenant_scope=%s AND owner_scope=%s",
                scope,
            )
            await cx.execute(
                "UPDATE pii.user_knowledge_generations SET generation=%s,"
                "trace_erasure_generation=trace_erasure_generation+1 "
                "WHERE tenant_scope=%s AND owner_scope=%s",
                (generation + 1, *scope),
            )

    async def commit_batch(
        self,
        principal: Principal,
        *,
        changes: tuple[KnowledgeChange, ...],
        expected_generation: int,
        idempotency_key: str,
        explicit_authority: bool = False,
        reflection_checkpoint_ref: str | None = None,
        reflection_cursor_ref: str | None = None,
    ) -> tuple[Narrative, ...]:
        if not idempotency_key.strip():
            raise ValueError("Idempotency key required")
        digest = fingerprint(
            [asdict(c) for c in changes]
            + [
                expected_generation,
                explicit_authority,
                reflection_checkpoint_ref,
                reflection_cursor_ref,
            ]
        )
        scope = self._scope(principal)
        async with self.database.transaction() as cx:
            # Shared order: owner retention -> origin tracking -> Runtime -> generation.
            # All signal refs are checked, including NO_CHANGE and RETIRE batches.
            refs = sorted(
                set(self.admitted_evidence_refs)
                | {r for c in changes for n in c.proposed for r in n.evidence_refs}
            )
            from pib.adapters.postgres.capabilities import PostgresCapabilities

            await PostgresCapabilities.in_transaction(cx, fence=True)
            prior_batch = await (
                await cx.execute(
                    "SELECT fingerprint FROM pii.user_knowledge_batches "
                    "WHERE tenant_scope=%s AND owner_scope=%s AND idempotency_key=%s",
                    (*scope, idempotency_key),
                )
            ).fetchone()
            if prior_batch is None:
                await require_feedback_learning(cx, scope[1], tuple(refs))
            if refs:
                await cx.execute(
                    "SELECT pg_advisory_xact_lock(hashtextextended(%s,0))",
                    (scope[1] + ":retention",),
                )
                await cx.execute(
                    "SELECT t.id FROM pii.tracking t JOIN pii.feedback_learning_origins o "
                    "ON o.owner_scope=t.owner_scope AND o.tracking_ref=t.id "
                    "JOIN pii.feedback_learning_evidence e ON e.owner_scope=o.owner_scope "
                    "AND e.feedback_ref=o.feedback_ref WHERE e.owner_scope=%s "
                    "AND e.evidence_ref=ANY(%s) ORDER BY t.id FOR UPDATE OF t",
                    (scope[1], refs),
                )
                invalid = await (
                    await cx.execute(
                        "SELECT 1 FROM unnest(%s::text[]) r WHERE NOT "
                        "pii.learning_origin_live(%s,r) LIMIT 1",
                        (refs, scope[1]),
                    )
                ).fetchone()
                if invalid:
                    raise KnowledgeDenied("Feedback learning source unavailable")
            if self.runtime_run_id is not None:
                run = await (
                    await cx.execute(
                        "SELECT status FROM pii.runs WHERE run_id=%s AND owner_scope=%s FOR UPDATE",
                        (self.runtime_run_id, scope[1]),
                    )
                ).fetchone()
                if not run or run["status"] not in {"CREATED", "RUNNING"}:
                    raise KnowledgeDenied("Runtime execution not active")
            generation = await self._lock_generation(cx, scope)
            controls = await (
                await cx.execute(
                    "SELECT learning_enabled FROM pii.user_knowledge_controls WHERE "
                    "tenant_scope=%s AND owner_scope=%s",
                    scope,
                )
            ).fetchone()
            if not explicit_authority and (not controls or not controls["learning_enabled"]):
                raise KnowledgeDenied("Learning consent unavailable")
            rows = await (
                await cx.execute(
                    "SELECT narrative_id,version,prose,basis,applicability,evidence_refs "
                    "FROM pii.user_knowledge_narratives "
                    "WHERE tenant_scope=%s AND owner_scope=%s",
                    scope,
                )
            ).fetchall()
            current = {
                r["narrative_id"]: Narrative(
                    r["narrative_id"],
                    r["version"],
                    r["prose"],
                    r["basis"],
                    r["applicability"],
                    tuple(r["evidence_refs"]),
                )
                for r in rows
            }
            receipt = await (
                await cx.execute(
                    "SELECT fingerprint,result_refs FROM pii.user_knowledge_batches "
                    "WHERE tenant_scope=%s AND owner_scope=%s AND idempotency_key=%s",
                    (*scope, idempotency_key),
                )
            ).fetchone()
            if receipt:
                if receipt["fingerprint"] != digest:
                    raise KnowledgeConflict("Idempotency conflict")
                outputs = []
                for ref in receipt["result_refs"]:
                    n = current.get(ref["id"])
                    if n is None or n.version != ref["version"]:
                        raise KnowledgeConflict("Receipt no longer current")
                    outputs.append(n)
                return tuple(outputs)
            if generation != expected_generation:
                raise KnowledgeConflict("Stale knowledge generation")
            if reflection_cursor_ref is not None:
                await cx.execute(
                    "SELECT pg_advisory_xact_lock(%s)",
                    (int(fingerprint([scope[1], "reflection"])[:15], 16),),
                )
                checkpoint = await (
                    await cx.execute(
                        "SELECT cursor_ref FROM pii.reflection_checkpoints WHERE owner_scope=%s",
                        (scope[1],),
                    )
                ).fetchone()
                if (checkpoint["cursor_ref"] if checkpoint else None) != reflection_checkpoint_ref:
                    raise KnowledgeConflict("Stale reflection checkpoint")
            for ref in {r for c in changes for n in c.proposed for r in n.evidence_refs}:
                row = await (
                    await cx.execute(
                        "SELECT 1 FROM pii.learning_evidence e JOIN "
                        "pii.learning_evidence_admission a "
                        "USING(owner_scope,evidence_ref) WHERE e.owner_scope=%s AND "
                        "e.evidence_ref=%s "
                        "AND NOT a.revoked AND e.expires_at>clock_timestamp() "
                        "AND pii.learning_origin_live(e.owner_scope,e.evidence_ref)",
                        (scope[1], ref),
                    )
                ).fetchone()
                if not row:
                    raise KnowledgeDenied("Learning evidence unavailable")
            deleted = await (
                await cx.execute(
                    "SELECT narrative_id FROM pii.user_knowledge_deleted WHERE "
                    "tenant_scope=%s AND owner_scope=%s",
                    scope,
                )
            ).fetchall()
            deleted_ids = {r["narrative_id"] for r in deleted}
            if any(n.id in deleted_ids for c in changes for n in c.proposed):
                raise KnowledgeConflict("Deleted narrative identity")
            next_state, outputs_tuple, history = apply_changes(current, changes)
            for n in history:
                if n.id not in next_state:
                    await cx.execute(
                        "INSERT INTO pii.user_knowledge_deleted VALUES (%s,%s,%s) ON "
                        "CONFLICT DO NOTHING",
                        (*scope, n.id),
                    )
            if explicit_authority:
                await cx.execute(
                    "UPDATE pii.user_knowledge_generations SET evidence_cutoff=now() "
                    "WHERE tenant_scope=%s AND owner_scope=%s",
                    scope,
                )
                await cx.execute(
                    "UPDATE pii.learning_evidence_admission SET revoked=true WHERE owner_scope=%s",
                    (scope[1],),
                )
            for n in history:
                await cx.execute(
                    "INSERT INTO "
                    "pii.user_knowledge_history(tenant_scope,owner_scope,narrative_id,"
                    "version,body) VALUES (%s,%s,%s,%s,%s)",
                    (*scope, n.id, n.version, Jsonb(asdict(n))),
                )
                await cx.execute(
                    "DELETE FROM pii.user_knowledge_narratives WHERE tenant_scope=%s "
                    "AND owner_scope=%s AND narrative_id=%s",
                    (*scope, n.id),
                )
            for n in outputs_tuple:
                await cx.execute(
                    "INSERT INTO "
                    "pii.user_knowledge_narratives(tenant_scope,owner_scope,narrative_id,"
                    "version,prose,basis,applicability,evidence_refs) VALUES "
                    "(%s,%s,%s,%s,%s,%s,%s,%s)",
                    (
                        *scope,
                        n.id,
                        n.version,
                        n.prose,
                        n.basis,
                        n.applicability,
                        Jsonb(n.evidence_refs),
                    ),
                )
            await cx.execute(
                "INSERT INTO pii.user_knowledge_batches VALUES (%s,%s,%s,%s,%s,%s)",
                (
                    *scope,
                    idempotency_key,
                    digest,
                    Jsonb([{"id": n.id, "version": n.version} for n in outputs_tuple]),
                    "COMMITTED" if changes else "NO_CHANGE",
                ),
            )
            if changes or explicit_authority:
                await cx.execute(
                    "UPDATE pii.user_knowledge_generations SET generation=%s WHERE "
                    "tenant_scope=%s AND owner_scope=%s",
                    (generation + 1, *scope),
                )
            if reflection_cursor_ref is not None:
                await cx.execute(
                    "INSERT INTO pii.reflection_checkpoints VALUES (%s,%s,%s) "
                    "ON CONFLICT(owner_scope) DO UPDATE SET "
                    "cursor_ref=EXCLUDED.cursor_ref,event_ref=EXCLUDED.event_ref",
                    (scope[1], reflection_cursor_ref, idempotency_key),
                )
            return outputs_tuple

    async def batch_status(self, principal: Principal, key: str) -> str | None:
        async with self.database.transaction() as cx:
            row = await (
                await cx.execute(
                    "SELECT outcome FROM pii.user_knowledge_batches WHERE "
                    "tenant_scope=%s AND owner_scope=%s AND idempotency_key=%s",
                    (*self._scope(principal), key),
                )
            ).fetchone()
            return str(row["outcome"]) if row else None

    async def register_management(
        self, principal: Principal, key: str, digest: str, expected_generation: int
    ) -> int:
        scope = self._scope(principal)
        async with self.database.transaction() as cx:
            generation = await self._lock_generation(cx, scope)
            row = await (
                await cx.execute(
                    "SELECT fingerprint,reserved_generation FROM pii.user_knowledge_management "
                    "WHERE "
                    "tenant_scope=%s AND owner_scope=%s AND idempotency_key=%s",
                    (*scope, key),
                )
            ).fetchone()
            if row:
                if row["fingerprint"] != digest:
                    raise KnowledgeConflict("Management idempotency conflict")
                return int(row["reserved_generation"])
            if generation != expected_generation:
                raise KnowledgeConflict("Stale knowledge generation")
            reserved = generation + 1
            await cx.execute(
                "INSERT INTO pii.user_knowledge_management VALUES (%s,%s,%s,%s,%s)",
                (*scope, key, digest, reserved),
            )
            await cx.execute(
                "UPDATE pii.user_knowledge_generations SET generation=%s,evidence_cutoff=now(),"
                "principal=%s WHERE tenant_scope=%s AND owner_scope=%s",
                (reserved, Jsonb(principal.model_dump(mode="json")), *scope),
            )
            await cx.execute(
                "UPDATE pii.learning_evidence_admission SET revoked=true WHERE owner_scope=%s",
                (scope[1],),
            )
            return reserved

    async def batch_result(self, principal: Principal, key: str) -> tuple[Narrative, ...] | None:
        scope = self._scope(principal)
        async with self.database.transaction() as cx:
            await self._lock_generation(cx, scope)
            row = await (
                await cx.execute(
                    "SELECT result_refs FROM pii.user_knowledge_batches WHERE "
                    "tenant_scope=%s AND owner_scope=%s AND idempotency_key=%s",
                    (*scope, key),
                )
            ).fetchone()
            if row is None:
                return None
            outputs = []
            for ref in row["result_refs"]:
                n = await (
                    await cx.execute(
                        "SELECT narrative_id,version,prose,basis,applicability,evidence_refs "
                        "FROM pii.user_knowledge_narratives WHERE "
                        "tenant_scope=%s AND owner_scope=%s AND narrative_id=%s",
                        (*scope, ref["id"]),
                    )
                ).fetchone()
                if n is None or n["version"] != ref["version"]:
                    raise KnowledgeConflict("Receipt no longer current")
                outputs.append(
                    Narrative(
                        n["narrative_id"],
                        n["version"],
                        n["prose"],
                        n["basis"],
                        n["applicability"],
                        tuple(n["evidence_refs"]),
                    )
                )
            return tuple(outputs)

    async def history(self, principal: Principal) -> tuple[Narrative, ...]:
        async with self.database.transaction() as cx:
            await cx.execute(
                "DELETE FROM pii.user_knowledge_history WHERE tenant_scope=%s AND "
                "owner_scope=%s AND retired_at <= now()-interval '30 days'",
                self._scope(principal),
            )
            rows = await (
                await cx.execute(
                    "SELECT body FROM pii.user_knowledge_history WHERE "
                    "tenant_scope=%s AND owner_scope=%s ORDER BY narrative_id,version",
                    self._scope(principal),
                )
            ).fetchall()
            return tuple(
                Narrative(**{**r["body"], "evidence_refs": tuple(r["body"]["evidence_refs"])})
                for r in rows
            )
