"""Bounded accepted-conversation admission in the existing monolith reconciler."""

from collections.abc import Awaitable, Callable
from typing import Protocol

from psycopg.types.json import Jsonb

from pib.adapters.postgres.database import Database, owner_scope
from pib.adapters.postgres.learning_evidence import PostgresLearningEvidence
from pib.adapters.postgres.user_knowledge import PostgresUserKnowledgeRepository
from pib.agents.intent_formation.models import UserInput
from pib.application.knowledge_capability import RestoreFence
from pib.application.models import TrackingRecord
from pib.core.errors import PortError
from pib.core.types import VersionEnvelope
from pib.identity.models import AuthorizationRequest, Principal
from pib.identity.ports import AuthorizationPort
from pib.memory.user_knowledge import KnowledgeConflict, KnowledgeDenied
from pib.observability.models import TelemetryEvent
from pib.observability.ports import TelemetryPort
from pib.persistence.models import ConversationEvidence
from pib.runtime.execution import RuntimeService
from pib.runtime.models import ResourceLimits, StartRequest
from pib.runtime.policy import fingerprint


class LearningSanitizer(Protocol):
    async def sanitize(self, principal: Principal, evidence: ConversationEvidence) -> str | None:
        """Return minimized privacy-approved text, or deny. Never a raw-chat fallback."""
        ...


class ConversationLearningDispatcher:
    def __init__(
        self,
        database: Database,
        runtime: RuntimeService,
        versions: VersionEnvelope,
        authorization: AuthorizationPort,
        restore_fence: RestoreFence,
        sanitizer: LearningSanitizer,
        telemetry: TelemetryPort,
        limits: ResourceLimits,
        *,
        owner_daily_limit: int = 20,
        global_daily_limit: int = 200,
    ) -> None:
        if owner_daily_limit < 1 or global_daily_limit < 1:
            raise ValueError("Positive learning admission limits required")
        self.owner_daily_limit, self.global_daily_limit = owner_daily_limit, global_daily_limit
        self.database, self.runtime, self.versions = database, runtime, versions
        self.authorization, self.restore_fence = authorization, restore_fence
        self.sanitizer, self.telemetry, self.limits = sanitizer, telemetry, limits
        self.cursor = ""
        self.version_resolver: Callable[[], Awaitable[VersionEnvelope]] | None = None

    async def sweep(self) -> None:
        async with self.database.transaction() as cx:
            rows = await (
                await cx.execute(
                    "SELECT t.record FROM pii.tracking t JOIN pii.runs r ON "
                    "r.owner_scope=t.owner_scope "
                    "AND r.run_id=t.record->'start'->>'agent_run_id' "
                    "WHERE t.removed_at IS NULL AND r.status='COMPLETED' "
                    "AND r.record->'snapshot'->>'result_ref' IS NOT NULL "
                    "AND t.record->>'learning_generation' IS NOT NULL AND t.id>%s "
                    "ORDER BY t.id LIMIT 20",
                    (self.cursor,),
                )
            ).fetchall()
        if not rows:
            self.cursor = ""
        for row in rows:
            record = TrackingRecord.model_validate(row["record"])
            self.cursor = record.id
            try:
                await self.opportunity(record)
            except Exception:
                # Per-owner isolation; no exception/source text in diagnostics.
                self.diagnostic(record.start.agent_run_id, "PENDING")

    def diagnostic(self, run_id: str, outcome: str) -> None:
        self.telemetry.emit(
            TelemetryEvent(
                name="learning.conversation.dispatch",
                agent_run_id=run_id,
                trace_ref=run_id,
                attributes={"outcome": outcome},
            )
        )

    async def opportunity(self, record: TrackingRecord) -> str:
        p, source_run = record.start.principal, record.start.agent_run_id
        scope = owner_scope(p)
        if record.learning_generation is None:
            return "NOT_REQUESTED"
        if not await self.restore_fence.verify():
            self.diagnostic(source_run, "RESTORE_RECONCILIATION_REQUIRED")
            return "UNAVAILABLE"
        allowed = await self.authorization.authorize(
            AuthorizationRequest(
                principal=p, action="pii.knowledge.learn", resource_ref="knowledge:owner"
            )
        )
        if not allowed.allowed:
            self.diagnostic(source_run, "AUTHORIZATION_DENIED")
            return "DENIED"
        knowledge = PostgresUserKnowledgeRepository(self.database)
        generation = record.learning_generation
        # Hold one source dispatch lock across admission and reservation. Evidence
        # append independently locks the owner's consent/deletion generation.
        async with self.database.transaction() as cx:
            await cx.execute(
                "SELECT pg_advisory_xact_lock(%s)",
                (int(fingerprint([scope, source_run, "conversation-learning"])[:15], 16),),
            )
            prior = await (
                await cx.execute(
                    "SELECT request,outcome FROM pii.conversation_learning_dispatches "
                    "WHERE owner_scope=%s AND source_run_id=%s",
                    (scope, source_run),
                )
            ).fetchone()
            if prior and prior["outcome"] != "RESERVED":
                return str(prior["outcome"])
            if prior:
                request = StartRequest.model_validate(prior["request"])
            else:
                # Recheck authoritative completion and current product ownership.
                current = await (
                    await cx.execute(
                        "SELECT 1 FROM pii.tracking t JOIN pii.runs r ON "
                        "r.owner_scope=t.owner_scope "
                        "AND r.run_id=t.record->'start'->>'agent_run_id' "
                        "WHERE t.id=%s AND t.owner_scope=%s AND t.removed_at IS NULL "
                        "AND r.run_id=%s AND r.status='COMPLETED' "
                        "AND r.record->'snapshot'->>'result_ref' IS NOT NULL",
                        (record.id, scope, source_run),
                    )
                ).fetchone()
                if not current:
                    return "INELIGIBLE"
                if (
                    not (await knowledge.controls(p)).learning_enabled
                    or await knowledge.generation(p) != generation
                ):
                    return "STALE"
                # Only this run's original input and explicit user responses.
                # Assistant output, context, and previous conversation history are excluded.
                refs = [
                    UserInput.model_validate(record.start.input["latest_user_input"]).evidence_ref
                ]
                answers = await (
                    await cx.execute(
                        "SELECT command->'request'->'response'->>'evidence_ref' AS ref "
                        "FROM pii.tracking_responses WHERE owner_scope=%s AND tracking_id=%s "
                        "AND command->'request'->>'agent_run_id'=%s ORDER BY question_id LIMIT 20",
                        (scope, record.id, source_run),
                    )
                ).fetchall()
                refs.extend(str(a["ref"]) for a in answers)
                sources = await (
                    await cx.execute(
                        "SELECT body FROM pii.evidence WHERE owner_scope=%s "
                        "AND evidence_ref=ANY(%s) "
                        "AND conversation_id=%s ORDER BY evidence_ref",
                        (scope, refs, str(record.start.input["conversation_id"])),
                    )
                ).fetchall()
                selected, total = [], 0
                for row in sources:
                    source = ConversationEvidence.model_validate(row["body"])
                    if source.role != "user":
                        continue
                    excerpt = await self.sanitizer.sanitize(p, source)
                    if not excerpt:
                        continue
                    total += len(excerpt.encode("utf-8"))
                    if total > 16000:
                        raise KnowledgeDenied("Sanitized context bound exceeded")
                    ref = "learning-source:" + fingerprint([scope, source_run, source.evidence_ref])
                    await PostgresLearningEvidence(self.database).append(
                        p,
                        ref=ref,
                        sanitized_excerpt=excerpt,
                        source_ref=source.evidence_ref,
                        expected_generation=generation,
                    )
                    selected.append(ref)
                identity = "conversation-learning:" + fingerprint([scope, source_run])
                request = StartRequest(
                    agent_run_id=identity,
                    principal=p,
                    agent_definition="knowledge-learning-v0.1",
                    idempotency_key="conversation",
                    versions=await self.version_resolver()
                    if self.version_resolver
                    else self.versions,
                    limits=self.limits,
                    input={
                        "event_ref": identity,
                        "mode": "IMMEDIATE",
                        "expected_generation": generation,
                        "evidence_refs": selected,
                    },
                )
                await cx.execute(
                    "INSERT INTO pii.conversation_learning_dispatches VALUES (%s,%s,%s,%s)",
                    (
                        scope,
                        source_run,
                        Jsonb(request.model_dump(mode="json")),
                        "RESERVED" if selected else "NO_CHANGE",
                    ),
                )
                if not selected:
                    return "NO_CHANGE"
            # Bound automatic consideration across owners without another queue,
            # schema or semantic classifier. The existing Runtime admission time
            # is authoritative. Exact admitted replays do not consume a new slot.
            await cx.execute(
                "SELECT pg_advisory_xact_lock(%s)",
                (int(fingerprint("conversation-learning-budget")[:15], 16),),
            )
            admitted = await (
                await cx.execute(
                    "SELECT 1 FROM pii.runs WHERE owner_scope=%s AND run_id=%s",
                    (scope, request.agent_run_id),
                )
            ).fetchone()
            if not admitted:
                counts = await (
                    await cx.execute(
                        "SELECT count(*) AS total, "
                        "count(*) FILTER (WHERE owner_scope=%s) AS owned FROM pii.runs "
                        "WHERE created_at>now()-interval '24 hours' "
                        "AND record->>'agent_definition'='knowledge-learning-v0.1' "
                        "AND starts_with(run_id, 'conversation-learning:')",
                        (scope,),
                    )
                ).fetchone()
                assert counts is not None
                if (
                    counts["owned"] >= self.owner_daily_limit
                    or counts["total"] >= self.global_daily_limit
                ):
                    self.diagnostic(source_run, "RATE_LIMITED")
                    return "RATE_LIMITED"  # Durable reservation retries when capacity returns.
            # Runtime admission stores the outbox before any Dapr delivery. A
            # lost acknowledgement replays this exact request, never a fresh generation.
            try:
                await self.runtime.start(request)
                outcome = "DISPATCHED"
            except (KnowledgeDenied, KnowledgeConflict):
                outcome = "STALE"
            except PortError as error:
                if error.error.category == "AUTHORIZATION_DENIED":
                    outcome = "DENIED"
                else:
                    self.diagnostic(source_run, "PENDING")
                    return "PENDING"
            await cx.execute(
                "UPDATE pii.conversation_learning_dispatches SET outcome=%s "
                "WHERE owner_scope=%s AND source_run_id=%s",
                (outcome, scope, source_run),
            )
        self.diagnostic(source_run, outcome)
        return outcome
