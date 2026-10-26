"""Trusted feedback origin handoff to existing User Understanding and Runtime."""

import json
from collections.abc import Awaitable, Callable
from typing import Any, Protocol, runtime_checkable

from psycopg import AsyncConnection
from psycopg.types.json import Jsonb

from pib.adapters.postgres.canonical_intents import PostgresCanonicalIntentRepository
from pib.adapters.postgres.capabilities import PostgresCapabilities
from pib.adapters.postgres.database import Database, owner_scope
from pib.adapters.postgres.learning_evidence import PostgresLearningEvidence
from pib.adapters.postgres.user_knowledge import PostgresUserKnowledgeRepository
from pib.application.feedback import FeedbackEffectOutcome, apply_effect_plan
from pib.application.knowledge_capability import RestoreFence
from pib.application.models import ProductError
from pib.application.services.briefs import BriefApplicationService
from pib.bootstrap.conversation_learning import LearningSanitizer
from pib.core.attention import AttentionFeedback
from pib.core.errors import PortError
from pib.core.feedback import (
    EFFECT_OWNER,
    FeedbackContext,
    FeedbackLearningContext,
    ReviewedFeedback,
)
from pib.core.types import VersionEnvelope
from pib.identity.models import AuthorizationRequest, Principal
from pib.identity.ports import AuthorizationPort
from pib.memory.user_knowledge import KnowledgeConflict, KnowledgeDenied, Narrative
from pib.persistence.models import ConversationEvidence
from pib.runtime.execution import RuntimeService
from pib.runtime.models import ResourceLimits, StartRequest
from pib.runtime.policy import fingerprint


@runtime_checkable
class FeedbackSanitizer(Protocol):
    async def sanitize_feedback(
        self, principal: Principal, evidence: ConversationEvidence, purpose: str
    ) -> str | None: ...


class FeedbackSources:
    def __init__(
        self,
        database: Database,
        briefs: BriefApplicationService,
        sanitizer: LearningSanitizer,
        restore: RestoreFence,
        authorization: AuthorizationPort,
    ) -> None:
        self.database, self.briefs, self.sanitizer = database, briefs, sanitizer
        self.restore, self.authorization = restore, authorization
        self.conversation_sponsor: Callable[[Principal, str], Awaitable[None]] | None = None
        self.conversation_source_check: Callable[[Principal, str], Awaitable[None]] | None = None

    async def require_adaptation(
        self,
        principal: Principal,
        feedback_ref: str,
        cx: AsyncConnection[dict[str, Any]] | None = None,
    ) -> None:
        if cx is None:
            async with self.database.transaction() as connection:
                await self.require_adaptation(principal, feedback_ref, connection)
            return
        settings = await PostgresCapabilities.in_transaction(cx, fence=True)
        admitted = await (
            await cx.execute(
                "SELECT pii.feedback_adaptation_admitted(%s,%s) AS admitted",
                (owner_scope(principal), feedback_ref),
            )
        ).fetchone()
        if not settings.enable_feedback_adaptation or not admitted or not admitted["admitted"]:
            raise KnowledgeDenied("Feedback adaptation unavailable for this origin")

    async def load(
        self,
        principal: Principal,
        feedback_ref: str,
        *,
        learning: bool = False,
        sponsor: bool = True,
    ) -> AttentionFeedback:
        if learning:
            await self.require_adaptation(principal, feedback_ref)
        if sponsor and self.conversation_sponsor:
            await self.conversation_sponsor(principal, feedback_ref)
        elif self.conversation_source_check:
            await self.conversation_source_check(principal, feedback_ref)
        if not await self.restore.verify():
            raise KnowledgeDenied("Restore reconciliation required")
        if not feedback_ref.startswith("atf_"):
            raise KnowledgeDenied("Feedback kind required")
        async with self.database.transaction() as cx:
            row = await (
                await cx.execute(
                    "SELECT f.body,o.tracking_ref,pii.feedback_origin_live(f.owner_scope,"
                    "f.feedback_ref) AS eligible FROM pii.attention_feedback f "
                    "JOIN pii.feedback_learning_origins o USING(owner_scope,feedback_ref) "
                    "WHERE f.owner_scope=%s AND f.feedback_ref=%s "
                    "AND f.expires_at>clock_timestamp()",
                    (owner_scope(principal), feedback_ref),
                )
            ).fetchone()
        if not row or (learning and not row["eligible"]):
            raise KnowledgeDenied("Feedback origin unavailable")
        original = AttentionFeedback.model_validate(row["body"])
        try:
            await self.briefs.read(
                principal, row["tracking_ref"], original.brief_ref, sources_only=True
            )
        except ProductError:
            raise KnowledgeDenied("Feedback source access unavailable") from None
        if learning:
            allowed = await self.authorization.authorize(
                AuthorizationRequest(
                    principal=principal,
                    action="pii.knowledge.learn",
                    resource_ref="knowledge:owner",
                )
            )
            if not allowed.allowed:
                raise KnowledgeDenied("Learning denied")
        return original

    async def sanitized(
        self,
        principal: Principal,
        feedback_ref: str,
    ) -> AttentionFeedback:
        original = await self.load(principal, feedback_ref)
        excerpt = await self.sanitizer.sanitize(
            principal,
            ConversationEvidence(
                evidence_ref=feedback_ref,
                conversation_id="feedback:" + feedback_ref,
                original_expression=original.expression,
                role="user",
            ),
        )
        if not excerpt or len(excerpt) > 2000:
            raise KnowledgeDenied("Feedback minimization unavailable")
        await self.load(principal, feedback_ref)
        return original.model_copy(update={"expression": excerpt})

    async def observation(self, principal: Principal, feedback_ref: str) -> AttentionFeedback:
        original = await self.load(principal, feedback_ref)
        if not isinstance(self.sanitizer, FeedbackSanitizer):
            raise KnowledgeDenied("Task feedback privacy policy unavailable")
        excerpt = await self.sanitizer.sanitize_feedback(
            principal,
            ConversationEvidence(
                evidence_ref=feedback_ref,
                conversation_id="feedback:" + feedback_ref,
                original_expression=original.expression,
                role="user",
            ),
            "OBSERVATION",
        )
        if not excerpt or len(excerpt) > 2000:
            raise KnowledgeDenied("Task feedback minimization unavailable")
        await self.load(principal, feedback_ref)
        return original.model_copy(update={"expression": excerpt})

    async def learning_contexts(
        self, principal: Principal, refs: tuple[str, ...]
    ) -> tuple[FeedbackLearningContext, ...]:
        refs = await self.feedback_refs(principal, refs)
        evidence = (
            await PostgresLearningEvidence(self.database).resolve(principal, refs) if refs else ()
        )
        for item in evidence:
            if item.source_ref.startswith("atf_"):
                await self.require_adaptation(principal, item.source_ref)
        return tuple(
            [
                FeedbackLearningContext(
                    evidence_ref=e.ref,
                    feedback_ref=e.source_ref,
                    context=await self.context(principal, e.source_ref, sponsor=False),
                )
                for e in evidence
                if e.source_ref.startswith("atf_")
            ]
        )

    async def feedback_refs(self, principal: Principal, refs: tuple[str, ...]) -> tuple[str, ...]:
        async with self.database.transaction() as cx:
            rows = await (
                await cx.execute(
                    "SELECT evidence_ref FROM pii.feedback_learning_evidence "
                    "WHERE owner_scope=%s AND evidence_ref=ANY(%s) ORDER BY evidence_ref",
                    (owner_scope(principal), list(refs)),
                )
            ).fetchall()
        return tuple(row["evidence_ref"] for row in rows)

    async def check_evidence(self, principal: Principal, refs: tuple[str, ...]) -> None:
        feedback_refs = await self.feedback_refs(principal, refs)
        if not feedback_refs:
            return
        evidence = await PostgresLearningEvidence(self.database).resolve(principal, feedback_refs)
        for item in evidence:
            await self.load(principal, item.source_ref, learning=True, sponsor=False)

    async def context(
        self,
        principal: Principal,
        feedback_ref: str,
        *,
        sponsor: bool = True,
        verify_against: FeedbackContext | None = None,
    ) -> FeedbackContext:
        original = await self.load(principal, feedback_ref, sponsor=sponsor)
        async with self.database.transaction() as cx:
            row = await (
                await cx.execute(
                    "SELECT o.*,t.record->'start'->'input'->>'conversation_id' AS conversation "
                    "FROM pii.feedback_learning_origins o JOIN pii.tracking t "
                    "ON t.owner_scope=o.owner_scope AND t.id=o.tracking_ref "
                    "WHERE o.owner_scope=%s AND o.feedback_ref=%s",
                    (owner_scope(principal), feedback_ref),
                )
            ).fetchone()
        if not row:
            raise KnowledgeDenied("Feedback context unavailable")
        canonical = await PostgresCanonicalIntentRepository(self.database).get_version(
            principal,
            row["conversation"],
            row["canonical_version"],
        )
        if canonical is None or canonical.canonical_ref != row["canonical_ref"]:
            raise KnowledgeDenied("Original feedback subject unavailable")
        brief = await self.briefs.repository.get(principal, row["tracking_ref"], original.brief_ref)
        if brief is None or not await self.briefs._live(principal, brief):
            raise KnowledgeDenied("Original feedback publication unavailable")
        description = json.dumps(
            {
                "accepted_need": canonical.semantic_payload.model_dump(mode="json"),
                "published_brief_title": brief.content.title,
                "published_brief": brief.content.model_dump(mode="json"),
                "limitation": "Only this saved need and published brief; no wider history assumed.",
            },
            ensure_ascii=False,
        )
        if len(description) > 16000:
            raise KnowledgeDenied("Feedback context bound exceeded")
        if verify_against is not None:
            from pib.adapters.model.local_knowledge_privacy import LocalKnowledgePrivacy

            # This policy admits CONTEXT verbatim or denies it. Never return or
            # admit the rebuilt unscreened value: only compare with prior admission.
            expected = FeedbackContext(
                description=description,
                canonical_ref=row["canonical_ref"],
                canonical_version=row["canonical_version"],
            )
            if type(self.sanitizer) is not LocalKnowledgePrivacy or expected != verify_against:
                raise KnowledgeDenied("Admitted feedback context changed")
            await self.load(principal, feedback_ref, sponsor=sponsor)
            return verify_against
        if not isinstance(self.sanitizer, FeedbackSanitizer):
            raise KnowledgeDenied("Task context privacy policy unavailable")
        sanitized = await self.sanitizer.sanitize_feedback(
            principal,
            ConversationEvidence(
                evidence_ref=feedback_ref,
                conversation_id="feedback:" + feedback_ref,
                original_expression=description,
                role="user",
            ),
            "CONTEXT",
        )
        if not sanitized or len(sanitized) > 16000:
            raise KnowledgeDenied("Feedback contextual minimization unavailable")
        await self.load(principal, feedback_ref, sponsor=sponsor)
        return FeedbackContext(
            description=sanitized,
            canonical_ref=row["canonical_ref"],
            canonical_version=row["canonical_version"],
        )

    async def check_contexts(
        self,
        principal: Principal,
        refs: tuple[str, ...],
        contexts: tuple[FeedbackLearningContext, ...],
    ) -> None:
        governed = await self.feedback_refs(principal, refs)
        evidence = (
            await PostgresLearningEvidence(self.database).resolve(principal, governed)
            if governed
            else ()
        )
        expected = {(e.ref, e.source_ref) for e in evidence if e.source_ref.startswith("atf_")}
        actual = {(c.evidence_ref, c.feedback_ref) for c in contexts}
        if expected != actual or len(actual) != len(contexts):
            raise KnowledgeDenied("Admitted feedback context set changed")
        for context in contexts:
            await self.require_adaptation(principal, context.feedback_ref)
            await self.context(
                principal, context.feedback_ref, sponsor=False, verify_against=context.context
            )

    async def revalidate_narratives(
        self,
        principal: Principal,
        narratives: tuple[Narrative, ...],
    ) -> None:
        refs = sorted({ref for n in narratives for ref in n.evidence_refs})
        async with self.database.transaction() as cx:
            rows = await (
                await cx.execute(
                    "SELECT DISTINCT feedback_ref FROM pii.feedback_learning_evidence "
                    "WHERE owner_scope=%s AND evidence_ref=ANY(%s)",
                    (owner_scope(principal), refs),
                )
            ).fetchall()
        for row in rows:
            await self.load(principal, row["feedback_ref"], sponsor=False)


class FeedbackLearning:
    def __init__(
        self,
        sources: FeedbackSources,
        runtime: RuntimeService,
        versions: VersionEnvelope,
        limits: ResourceLimits,
    ) -> None:
        if versions.capability_versions.get("feedback-learning-review") != "v0.1":
            raise ValueError("Independent feedback learning review version required")
        self.sources, self.runtime, self.versions, self.limits = sources, runtime, versions, limits
        self.version_resolver: Callable[[], Awaitable[VersionEnvelope]] | None = None
        self.conversation_dispatch_guard = False

    async def consider(
        self,
        principal: Principal,
        feedback_ref: str,
        position: int,
    ) -> tuple[str, str | None]:
        if self.conversation_dispatch_guard:
            from pib.model.guarded import model_dispatch_scope

            async def check() -> None:
                await self.sources.load(principal, feedback_ref, learning=True)

            async with model_dispatch_scope(check):
                return await self._consider(principal, feedback_ref, position)
        return await self._consider(principal, feedback_ref, position)

    async def _consider(
        self, principal: Principal, feedback_ref: str, position: int
    ) -> tuple[str, str | None]:
        # All values originate in reviewed effect positions and trusted source lookup.
        if position < 0 or position >= 12:
            raise ValueError("Feedback effect bound exceeded")
        # Authorize source access even when recovering a content-free historic receipt.
        source = await self.sources.load(principal, feedback_ref)
        db, scope = self.sources.database, owner_scope(principal)
        async with db.transaction() as cx:
            old = await (
                await cx.execute(
                    "SELECT request FROM pii.feedback_effect_dispatches WHERE owner_scope=%s "
                    "AND feedback_ref=%s AND position=%s",
                    (scope, feedback_ref, position),
                )
            ).fetchone()
        if old:
            request = StartRequest.model_validate(old["request"])
        else:
            await self.sources.load(principal, feedback_ref, learning=True)
            minimized = await self.sources.sanitized(principal, feedback_ref)
            knowledge = PostgresUserKnowledgeRepository(db)
            generation = await knowledge.generation(principal)
            evidence_ref = "feedback-learning:" + fingerprint([scope, feedback_ref])
            excerpt = json.dumps(
                {
                    "source_kind": "FEEDBACK",
                    "scope": source.scope,
                    "kind": source.kind,
                    "original_expression": minimized.expression,
                    "brief_ref": source.brief_ref,
                },
                ensure_ascii=False,
            )
            await PostgresLearningEvidence(db).append(
                principal,
                ref=evidence_ref,
                sanitized_excerpt=excerpt,
                source_ref=feedback_ref,
                expected_generation=generation,
                source_occurred_at=source.recorded_at,
            )
            event = "feedback-learning:" + fingerprint([scope, feedback_ref, position])
            request = StartRequest(
                agent_run_id=event,
                principal=principal,
                agent_definition="knowledge-learning-v0.1",
                idempotency_key="feedback",
                versions=await self.version_resolver() if self.version_resolver else self.versions,
                limits=self.limits,
                input={
                    "event_ref": event,
                    "mode": "IMMEDIATE",
                    "expected_generation": generation,
                    "evidence_refs": [evidence_ref],
                },
            )
            async with db.transaction() as cx:
                await self.sources.require_adaptation(principal, feedback_ref, cx)
                await cx.execute(
                    "INSERT INTO pii.feedback_effect_dispatches VALUES (%s,%s,%s,%s) "
                    "ON CONFLICT DO NOTHING",
                    (scope, feedback_ref, position, Jsonb(request.model_dump(mode="json"))),
                )
                row = await (
                    await cx.execute(
                        "SELECT request FROM pii.feedback_effect_dispatches WHERE owner_scope=%s "
                        "AND feedback_ref=%s AND position=%s",
                        (scope, feedback_ref, position),
                    )
                ).fetchone()
                assert row is not None
                request = StartRequest.model_validate(row["request"])
        refs = request.input["evidence_refs"]
        if not isinstance(refs, list):
            raise KnowledgeDenied("Invalid feedback learning reservation")
        knowledge = PostgresUserKnowledgeRepository(db)
        terminal = await knowledge.batch_status(principal, str(request.input["event_ref"]))
        if terminal:
            return terminal, request.agent_run_id
        digest = fingerprint(
            [
                str(request.input["event_ref"]),
                tuple(str(x) for x in refs),
                "IMMEDIATE",
                request.input["expected_generation"],
            ]
        )
        outcome = await PostgresLearningEvidence(db).outcome(
            principal,
            str(request.input["event_ref"]),
            digest,
        )
        if outcome:
            return (
                {"FIDELITY_REJECTED": "REJECTED", "FIDELITY_REVISION_REQUIRED": "REJECTED"}.get(
                    outcome, outcome
                )
            ), request.agent_run_id
        try:
            existing_run = await self.runtime.repository.get(principal, request.agent_run_id)
        except PortError as error:
            if error.error.code != "RUN_UNAVAILABLE":
                raise
            existing_run = None
        if existing_run is not None:
            # Reading a durable dispatch is not permission to initiate adaptation.
            # Keep active/unknown work pending so its real financial exposure survives.
            return (
                "FAILED"
                if existing_run.snapshot.status in {"FAILED", "CANCELLED", "COMPLETED"}
                else "DISPATCHED"
            ), request.agent_run_id
        await self.sources.check_evidence(principal, tuple(str(x) for x in refs))
        snapshot = await self.runtime.start(request)
        if snapshot.status in {"FAILED", "CANCELLED"}:
            return "FAILED", request.agent_run_id
        # A captured receipt or dispatch is never represented as learned knowledge.
        return "DISPATCHED", request.agent_run_id


class FeedbackEffectLedger:
    """Reference-only plans and append-only outcomes; recovery does not re-interpret."""

    def __init__(self, learning: FeedbackLearning) -> None:
        self.learning, self.sources = learning, learning.sources

    async def capture(self, principal: Principal, reviewed: ReviewedFeedback) -> None:
        if not reviewed.accepted():
            return
        await self.sources.load(principal, reviewed.feedback.feedback_ref)
        plan = [
            {"kind": e.kind, "depends_on": list(e.depends_on)}
            for e in reviewed.interpretation.effects
        ]
        scope, ref = owner_scope(principal), reviewed.feedback.feedback_ref
        async with self.sources.database.transaction() as cx:
            await self.sources.require_adaptation(principal, ref, cx)
            await cx.execute(
                "INSERT INTO pii.feedback_effect_plans VALUES (%s,%s,%s,%s) ON CONFLICT DO NOTHING",
                (scope, ref, reviewed.digest(), Jsonb(plan)),
            )
            prior = await (
                await cx.execute(
                    "SELECT fingerprint,plan FROM pii.feedback_effect_plans "
                    "WHERE owner_scope=%s AND feedback_ref=%s",
                    (scope, ref),
                )
            ).fetchone()
            if not prior or prior["fingerprint"] != reviewed.digest() or prior["plan"] != plan:
                raise KnowledgeConflict("Feedback plan differs from reviewed effects")

    async def reconcile(
        self,
        principal: Principal,
        feedback_ref: str,
    ) -> tuple[FeedbackEffectOutcome, ...]:
        await self.sources.load(principal, feedback_ref)
        scope, db = owner_scope(principal), self.sources.database
        async with db.transaction() as cx:
            row = await (
                await cx.execute(
                    "SELECT plan FROM pii.feedback_effect_plans "
                    "WHERE owner_scope=%s AND feedback_ref=%s",
                    (scope, feedback_ref),
                )
            ).fetchone()
            if not row:
                return ()
            rows = await (
                await cx.execute(
                    "SELECT DISTINCT ON(position) * FROM pii.feedback_effect_outcomes "
                    "WHERE owner_scope=%s AND feedback_ref=%s ORDER BY position,version DESC",
                    (scope, feedback_ref),
                )
            ).fetchall()
        plan = tuple((e["kind"], tuple(e["depends_on"])) for e in row["plan"])
        previous = tuple(
            FeedbackEffectOutcome(
                r["position"],
                EFFECT_OWNER[plan[r["position"]][0]],
                r["status"],
                r["operation_ref"],
            )
            for r in rows
        )
        outcomes = await apply_effect_plan(principal, feedback_ref, plan, self.learning, previous)
        async with db.transaction() as cx:
            await cx.execute(
                "SELECT pg_advisory_xact_lock(%s)",
                (int(fingerprint([scope, feedback_ref, "effect-outcomes"])[:15], 16),),
            )
            for result in outcomes:
                old = await (
                    await cx.execute(
                        "SELECT * FROM pii.feedback_effect_outcomes WHERE owner_scope=%s "
                        "AND feedback_ref=%s AND position=%s ORDER BY version DESC LIMIT 1",
                        (scope, feedback_ref, result.position),
                    )
                ).fetchone()
                if old and (old["status"], old["operation_ref"]) == (
                    result.status,
                    result.operation_ref,
                ):
                    continue
                if old and old["status"] in {
                    "COMMITTED",
                    "NO_CHANGE",
                    "REJECTED",
                    "FAILED",
                    "DENIED",
                    "STALE",
                    "UNSUPPORTED",
                    "CLARIFICATION_REQUIRED",
                }:
                    continue
                await cx.execute(
                    "INSERT INTO pii.feedback_effect_outcomes VALUES (%s,%s,%s,%s,%s,%s)",
                    (
                        scope,
                        feedback_ref,
                        result.position,
                        old["version"] + 1 if old else 1,
                        result.status,
                        result.operation_ref,
                    ),
                )
        return outcomes
