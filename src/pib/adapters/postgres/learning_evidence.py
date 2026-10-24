"""Minimized evidence and content-free terminal reflection receipts."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from pib.adapters.postgres.capabilities import PostgresCapabilities
from pib.adapters.postgres.database import Database, owner_scope
from pib.adapters.postgres.user_knowledge import PostgresUserKnowledgeRepository
from pib.core.errors import ErrorCategory
from pib.identity.models import Principal
from pib.memory.technical_privacy import contains_obvious_secret_or_payment_data
from pib.memory.user_knowledge import KnowledgeConflict, KnowledgeDenied
from pib.runtime.policy import fail, fingerprint


@dataclass(frozen=True)
class LearningEvidence:
    ref: str
    excerpt: str
    source_ref: str
    expires_at: datetime
    source_occurred_at: datetime | None = None


class PostgresLearningEvidence:
    def __init__(self, database: Database) -> None:
        self.database = database
        self.knowledge = PostgresUserKnowledgeRepository(database)

    async def register_event(
        self, principal: Principal, event: str, digest: str, run_id: str
    ) -> None:
        async with self.database.transaction() as cx:
            await cx.execute(
                "INSERT INTO pii.learning_events VALUES (%s,%s,%s,%s) ON CONFLICT DO NOTHING",
                (owner_scope(principal), event, digest, run_id),
            )
            row = await (
                await cx.execute(
                    "SELECT fingerprint,run_id FROM pii.learning_events WHERE "
                    "owner_scope=%s AND event_ref=%s",
                    (owner_scope(principal), event),
                )
            ).fetchone()
            if not row or (row["fingerprint"], row["run_id"]) != (digest, run_id):
                raise KnowledgeConflict("Learning event already registered")

    async def append(
        self,
        principal: Principal,
        *,
        ref: str,
        sanitized_excerpt: str,
        source_ref: str,
        expected_generation: int,
        source_occurred_at: datetime | None = None,
    ) -> None:
        """Trusted privacy-reviewed ingestion only, never direct raw-chat intake."""
        if (
            not ref.strip()
            or not source_ref.strip()
            or not sanitized_excerpt.strip()
            or len(sanitized_excerpt) > 16000
            or contains_obvious_secret_or_payment_data(sanitized_excerpt)
        ):
            raise KnowledgeDenied("Evidence not admissible")
        scope = self.knowledge._scope(principal)
        async with self.database.transaction() as cx:
            settings = await PostgresCapabilities.in_transaction(cx, fence=True)
            origin = await (
                await cx.execute(
                    "SELECT pii.feedback_adaptation_admitted(owner_scope,feedback_ref) AS live "
                    "FROM pii.feedback_learning_origins WHERE owner_scope=%s AND feedback_ref=%s",
                    (scope[1], source_ref),
                )
            ).fetchone()
            existing = await (
                await cx.execute(
                    "SELECT 1 FROM pii.learning_evidence WHERE owner_scope=%s AND evidence_ref=%s",
                    (scope[1], ref),
                )
            ).fetchone()
            if (
                origin
                and not existing
                and (not settings.enable_feedback_adaptation or not origin["live"])
            ):
                raise KnowledgeDenied("Feedback adaptation unavailable for new evidence")
            await cx.execute(
                "SELECT pg_advisory_xact_lock(hashtextextended(%s,0))",
                (scope[1] + ":retention",),
            )
            generation = await self.knowledge._lock_generation(cx, scope)
            revoked = await (
                await cx.execute(
                    "SELECT 1 FROM pii.evidence_revocations WHERE owner_scope=%s "
                    "AND evidence_ref=%s",
                    (scope[1], source_ref),
                )
            ).fetchone()
            if revoked:
                raise KnowledgeDenied("Source revoked")
            original = await (
                await cx.execute(
                    "SELECT created_at FROM pii.evidence WHERE owner_scope=%s AND evidence_ref=%s",
                    (scope[1], source_ref),
                )
            ).fetchone()
            if original is not None:
                source_occurred_at = original["created_at"]
                if source_occurred_at is None:
                    raise KnowledgeDenied("Source age unknown")
            if source_occurred_at is not None:
                now = datetime.now(UTC)
                if (
                    source_occurred_at.tzinfo is None
                    or source_occurred_at > now
                    or source_occurred_at <= now - timedelta(days=30)
                ):
                    raise KnowledgeDenied("Source outside retention window")
            cutoff = await (
                await cx.execute(
                    "SELECT evidence_cutoff FROM pii.user_knowledge_generations "
                    "WHERE tenant_scope=%s AND owner_scope=%s",
                    scope,
                )
            ).fetchone()
            assert cutoff is not None
            if cutoff["evidence_cutoff"] is not None:
                # Timestamp comes from trusted source ingestion, never the learner.
                # Unknown-age/surviving history cannot be newly admitted after a
                # correction/deletion merely by assigning a fresh evidence ID.
                if (
                    source_occurred_at is None
                    or source_occurred_at.tzinfo is None
                    or source_occurred_at <= cutoff["evidence_cutoff"]
                ):
                    raise KnowledgeDenied("Source predates deletion or correction")
            row = await (
                await cx.execute(
                    "SELECT learning_enabled FROM pii.user_knowledge_controls "
                    "WHERE tenant_scope=%s AND owner_scope=%s",
                    scope,
                )
            ).fetchone()
            if not row or not row["learning_enabled"] or generation != expected_generation:
                raise KnowledgeDenied("Evidence consent or generation revoked")
            admission = await (
                await cx.execute(
                    "SELECT revoked FROM pii.learning_evidence_admission WHERE "
                    "owner_scope=%s AND evidence_ref=%s",
                    (scope[1], ref),
                )
            ).fetchone()
            if admission and admission["revoked"]:
                raise KnowledgeDenied("Evidence revoked")
            await cx.execute(
                "INSERT INTO "
                "pii.learning_evidence(owner_scope,evidence_ref,sanitized_excerpt,"
                "source_ref,source_occurred_at) "
                "VALUES (%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING",
                (scope[1], ref, sanitized_excerpt, source_ref, source_occurred_at),
            )
            stored = await (
                await cx.execute(
                    "SELECT sanitized_excerpt,source_ref,expires_at>now() AS live "
                    "FROM pii.learning_evidence "
                    "WHERE owner_scope=%s AND evidence_ref=%s",
                    (scope[1], ref),
                )
            ).fetchone()
            if not stored or not stored["live"]:
                raise KnowledgeDenied("Evidence expired")
            if (stored["sanitized_excerpt"], stored["source_ref"]) != (
                sanitized_excerpt,
                source_ref,
            ):
                raise KnowledgeConflict("Evidence idempotency conflict")
            await cx.execute(
                "INSERT INTO "
                "pii.learning_evidence_admission(owner_scope,evidence_ref) VALUES "
                "(%s,%s) ON CONFLICT DO NOTHING",
                (scope[1], ref),
            )

    async def resolve(
        self, principal: Principal, refs: tuple[str, ...]
    ) -> tuple[LearningEvidence, ...]:
        if len(refs) > 100 or len(set(refs)) != len(refs):
            raise KnowledgeDenied("Evidence bound exceeded")
        async with self.database.transaction() as cx:
            rows = await (
                await cx.execute(
                    "SELECT e.* FROM pii.learning_evidence e JOIN "
                    "pii.learning_evidence_admission a "
                    "USING(owner_scope,evidence_ref) WHERE e.owner_scope=%s AND "
                    "e.evidence_ref=ANY(%s) "
                    "AND NOT a.revoked AND e.expires_at>clock_timestamp() "
                    "AND pii.learning_origin_live(e.owner_scope,e.evidence_ref)",
                    (owner_scope(principal), list(refs)),
                )
            ).fetchall()
            if len(rows) != len(refs):
                raise KnowledgeDenied("Evidence unavailable")
            by_ref = {
                r["evidence_ref"]: LearningEvidence(
                    r["evidence_ref"],
                    r["sanitized_excerpt"],
                    r["source_ref"],
                    r["expires_at"],
                    r["source_occurred_at"],
                )
                for r in rows
            }
            return tuple(by_ref[ref] for ref in refs)

    @asynccontextmanager
    async def reflection_scope(self, principal: Principal) -> AsyncIterator[bool]:
        """One reflective semantic worker per owner; crash releases the lock."""
        async with self.database.transaction() as cx:
            row = await (
                await cx.execute(
                    "SELECT pg_try_advisory_xact_lock(%s) AS acquired",
                    (int(fingerprint([owner_scope(principal), "reflection-work"])[:15], 16),),
                )
            ).fetchone()
            assert row is not None
            yield bool(row["acquired"])

    async def checkpoint(self, principal: Principal) -> str | None:
        async with self.database.transaction() as cx:
            row = await (
                await cx.execute(
                    "SELECT cursor_ref FROM pii.reflection_checkpoints WHERE owner_scope=%s",
                    (owner_scope(principal),),
                )
            ).fetchone()
            return str(row["cursor_ref"]) if row else None

    async def outcome(self, principal: Principal, event_ref: str, digest: str) -> str | None:
        async with self.database.transaction() as cx:
            row = await (
                await cx.execute(
                    "SELECT fingerprint,outcome FROM pii.learning_outcomes WHERE "
                    "owner_scope=%s AND event_ref=%s",
                    (owner_scope(principal), event_ref),
                )
            ).fetchone()
            if row and row["fingerprint"] != digest:
                raise KnowledgeConflict("Event idempotency conflict")
            return str(row["outcome"]) if row else None

    async def finish(
        self,
        principal: Principal,
        event_ref: str,
        digest: str,
        outcome: str,
        cursor_ref: str | None = None,
        expected_checkpoint_ref: str | None = None,
        expected_generation: int | None = None,
    ) -> None:
        async with self.database.transaction() as cx:
            generation = None
            if expected_generation is not None:
                generation = await self.knowledge._lock_generation(
                    cx, self.knowledge._scope(principal)
                )
            await cx.execute(
                "SELECT pg_advisory_xact_lock(%s)",
                (int(fingerprint([owner_scope(principal), "reflection"])[:15], 16),),
            )
            inserted = (
                await cx.execute(
                    "INSERT INTO pii.learning_outcomes VALUES (%s,%s,%s,%s,%s) "
                    "ON CONFLICT DO NOTHING",
                    (owner_scope(principal), event_ref, digest, outcome, cursor_ref),
                )
            ).rowcount
            row = await (
                await cx.execute(
                    "SELECT fingerprint,outcome,cursor_ref FROM pii.learning_outcomes "
                    "WHERE owner_scope=%s AND event_ref=%s",
                    (owner_scope(principal), event_ref),
                )
            ).fetchone()
            if not row or (row["fingerprint"], row["outcome"], row["cursor_ref"]) != (
                digest,
                outcome,
                cursor_ref,
            ):
                raise KnowledgeConflict("Terminal outcome conflict")
            if (
                inserted
                and cursor_ref is not None
                and outcome in {"COMMITTED", "NO_CHANGE", "FIDELITY_REJECTED"}
            ):
                current = await (
                    await cx.execute(
                        "SELECT cursor_ref,event_ref FROM pii.reflection_checkpoints "
                        "WHERE owner_scope=%s",
                        (owner_scope(principal),),
                    )
                ).fetchone()
                if (
                    current
                    and current["event_ref"] == event_ref
                    and current["cursor_ref"] == cursor_ref
                ):
                    return  # checkpoint and knowledge batch were committed atomically
                if expected_generation is not None and generation != expected_generation:
                    return  # deletion/correction/consent cannot advance a stale rejection cursor
                if (current["cursor_ref"] if current else None) != expected_checkpoint_ref:
                    raise fail(ErrorCategory.CONCURRENCY_CONFLICT, "REFLECTION_CHECKPOINT_STALE")
                await cx.execute(
                    "INSERT INTO pii.reflection_checkpoints VALUES (%s,%s,%s) "
                    "ON CONFLICT(owner_scope) DO UPDATE SET "
                    "cursor_ref=EXCLUDED.cursor_ref,event_ref=EXCLUDED.event_ref",
                    (owner_scope(principal), cursor_ref, event_ref),
                )
