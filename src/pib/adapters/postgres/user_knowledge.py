"""Owner-scoped transactional PostgreSQL user-knowledge adapter.

Semantic learning, consent acquisition and privacy screening belong to trusted
application services, not this storage adapter.
"""
import hashlib
import json

from pib.adapters.postgres.database import Database, owner_scope
from pib.identity.models import Principal
from pib.memory.user_knowledge import (
    KnowledgeConflict,
    KnowledgeControls,
    KnowledgeDenied,
    Narrative,
)


class PostgresUserKnowledgeRepository:
    def __init__(self, database: Database) -> None:
        self.database = database

    @staticmethod
    def _scope(principal: Principal) -> tuple[str, str]:
        # Use the repository's established owner fingerprint; tenant tag
        # distinguishes absent tenant from any user-supplied tenant string.
        return (principal.tenant_id or "", owner_scope(principal))

    async def _lock_generation(self, connection, scope: tuple[str, str]) -> int:
        await connection.execute(
            "INSERT INTO pii.user_knowledge_generations(tenant_scope,owner_scope) "
            "VALUES (%s,%s) ON CONFLICT DO NOTHING", scope
        )
        row = await (await connection.execute(
            "SELECT generation FROM pii.user_knowledge_generations "
            "WHERE tenant_scope=%s AND owner_scope=%s FOR UPDATE", scope
        )).fetchone()
        return int(row["generation"])

    async def controls(self, principal: Principal) -> KnowledgeControls:
        scope = self._scope(principal)
        async with self.database.transaction() as cx:
            row = await (await cx.execute(
                "SELECT learning_enabled,personalization_enabled,revision "
                "FROM pii.user_knowledge_controls WHERE tenant_scope=%s AND owner_scope=%s",
                scope
            )).fetchone()
        if row is None:
            return KnowledgeControls()
        return KnowledgeControls(
            row["learning_enabled"], row["personalization_enabled"], row["revision"]
        )

    async def set_controls(
        self, principal: Principal, *, learning: bool, personalization: bool
    ) -> KnowledgeControls:
        scope = self._scope(principal)
        async with self.database.transaction() as cx:
            generation = await self._lock_generation(cx, scope)
            row = await (await cx.execute(
                "INSERT INTO pii.user_knowledge_controls "
                "(tenant_scope,owner_scope,learning_enabled,personalization_enabled,revision) "
                "VALUES (%s,%s,%s,%s,1) "
                "ON CONFLICT (tenant_scope,owner_scope) DO UPDATE SET "
                "learning_enabled=EXCLUDED.learning_enabled,"
                "personalization_enabled=EXCLUDED.personalization_enabled,"
                "revision=pii.user_knowledge_controls.revision+1,updated_at=now() "
                "RETURNING revision", (*scope, learning, personalization)
            )).fetchone()
            await cx.execute(
                "UPDATE pii.user_knowledge_generations SET generation=%s "
                "WHERE tenant_scope=%s AND owner_scope=%s", (generation+1, *scope)
            )
        return KnowledgeControls(learning, personalization, int(row["revision"]))

    async def generation(self, principal: Principal) -> int:
        scope = self._scope(principal)
        async with self.database.transaction() as cx:
            row = await (await cx.execute(
                "SELECT generation FROM pii.user_knowledge_generations "
                "WHERE tenant_scope=%s AND owner_scope=%s", scope
            )).fetchone()
        return int(row["generation"]) if row else 0

    async def list_active(
        self, principal: Principal, *, for_personalization: bool = False
    ) -> tuple[Narrative, ...]:
        scope = self._scope(principal)
        async with self.database.transaction() as cx:
            if for_personalization:
                row = await (await cx.execute(
                    "SELECT personalization_enabled FROM pii.user_knowledge_controls "
                    "WHERE tenant_scope=%s AND owner_scope=%s", scope
                )).fetchone()
                if not row or not row["personalization_enabled"]:
                    return ()
            records = await (await cx.execute(
                "SELECT narrative_id,version,prose,basis FROM pii.user_knowledge_narratives "
                "WHERE tenant_scope=%s AND owner_scope=%s ORDER BY narrative_id", scope
            )).fetchall()
        return tuple(
            Narrative(r["narrative_id"], int(r["version"]), r["prose"], r["basis"])
            for r in records
        )

    async def commit(self, principal: Principal, *, narrative_id: str, prose: str,
                     expected_version: int | None, idempotency_key: str,
                     basis: str = "EXPLICIT", expected_generation: int | None = None) -> Narrative:
        if not narrative_id.strip() or not prose.strip() or not idempotency_key.strip():
            raise ValueError("Narrative ID, prose and idempotency key required")
        if basis not in {"EXPLICIT", "OBSERVED", "INFERRED", "MIXED"}:
            raise ValueError("Unsupported basis")
        scope = self._scope(principal)
        fingerprint = hashlib.sha256(json.dumps(
            [narrative_id, prose, expected_version, basis, expected_generation],
            ensure_ascii=False, separators=(",", ":")
        ).encode()).hexdigest()
        async with self.database.transaction() as cx:
            generation = await self._lock_generation(cx, scope)
            control = await (await cx.execute(
                "SELECT learning_enabled FROM pii.user_knowledge_controls "
                "WHERE tenant_scope=%s AND owner_scope=%s", scope
            )).fetchone()
            if not control or not control["learning_enabled"]:
                raise KnowledgeDenied("Learning consent unavailable")
            previous = await (await cx.execute(
                "SELECT request_fingerprint,result_narrative_id,result_version "
                "FROM pii.user_knowledge_operations WHERE tenant_scope=%s AND owner_scope=%s "
                "AND idempotency_key=%s", (*scope, idempotency_key)
            )).fetchone()
            if previous:
                if previous["request_fingerprint"] != fingerprint:
                    raise KnowledgeConflict("Idempotency conflict")
                item = await (await cx.execute(
                    "SELECT narrative_id,version,prose,basis FROM pii.user_knowledge_narratives "
                    "WHERE tenant_scope=%s AND owner_scope=%s AND narrative_id=%s",
                    (*scope, previous["result_narrative_id"])
                )).fetchone()
                if item is None or item["version"] != previous["result_version"]:
                    raise KnowledgeConflict("Receipt no longer current")
                return Narrative(
                    item["narrative_id"], item["version"], item["prose"], item["basis"]
                )
            if expected_generation is not None and expected_generation != generation:
                raise KnowledgeConflict("Stale knowledge generation")
            current = await (await cx.execute(
                "SELECT version FROM pii.user_knowledge_narratives "
                "WHERE tenant_scope=%s AND owner_scope=%s AND narrative_id=%s",
                (*scope, narrative_id)
            )).fetchone()
            if (int(current["version"]) if current else None) != expected_version:
                raise KnowledgeConflict("Stale narrative version")
            version = (expected_version or 0) + 1
            await cx.execute(
                "INSERT INTO pii.user_knowledge_narratives "
                "(tenant_scope,owner_scope,narrative_id,version,prose,basis) "
                "VALUES (%s,%s,%s,%s,%s,%s) "
                "ON CONFLICT (tenant_scope,owner_scope,narrative_id) DO UPDATE SET "
                "version=EXCLUDED.version,prose=EXCLUDED.prose,"
                "basis=EXCLUDED.basis,updated_at=now()",
                (*scope, narrative_id, version, prose, basis)
            )
            await cx.execute(
                "INSERT INTO pii.user_knowledge_operations "
                "(tenant_scope,owner_scope,idempotency_key,request_fingerprint,"
                "result_narrative_id,result_version) "
                "VALUES (%s,%s,%s,%s,%s,%s)",
                (*scope, idempotency_key, fingerprint, narrative_id, version)
            )
            await cx.execute(
                "UPDATE pii.user_knowledge_generations SET generation=%s "
                "WHERE tenant_scope=%s AND owner_scope=%s", (generation+1, *scope)
            )
            return Narrative(narrative_id, version, prose, basis)

    async def delete(self, principal: Principal, narrative_id: str) -> bool:
        scope = self._scope(principal)
        async with self.database.transaction() as cx:
            generation = await self._lock_generation(cx, scope)
            result = await (await cx.execute(
                "DELETE FROM pii.user_knowledge_narratives "
                "WHERE tenant_scope=%s AND owner_scope=%s AND narrative_id=%s "
                "RETURNING narrative_id",
                (*scope, narrative_id)
            )).fetchone()
            await cx.execute(
                "DELETE FROM pii.user_knowledge_operations "
                "WHERE tenant_scope=%s AND owner_scope=%s AND result_narrative_id=%s",
                (*scope, narrative_id)
            )
            await cx.execute(
                "UPDATE pii.user_knowledge_generations SET generation=%s "
                "WHERE tenant_scope=%s AND owner_scope=%s", (generation+1, *scope)
            )
            return result is not None

    async def clear_all(self, principal: Principal) -> None:
        scope = self._scope(principal)
        async with self.database.transaction() as cx:
            generation = await self._lock_generation(cx, scope)
            await cx.execute(
                "DELETE FROM pii.user_knowledge_narratives "
                "WHERE tenant_scope=%s AND owner_scope=%s", scope
            )
            await cx.execute(
                "DELETE FROM pii.user_knowledge_operations "
                "WHERE tenant_scope=%s AND owner_scope=%s", scope
            )
            await cx.execute(
                "UPDATE pii.user_knowledge_generations SET generation=%s "
                "WHERE tenant_scope=%s AND owner_scope=%s", (generation+1, *scope)
            )
