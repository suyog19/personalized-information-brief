"""Existing Cluster 5 handoff; no new interpretation, consent or memory authority."""

from typing import Any

from pib.adapters.postgres.database import owner_scope
from pib.bootstrap.conversation_execution import settle_activity
from pib.identity.models import Principal
from pib.memory.user_knowledge import KnowledgeDenied
from pib.runtime.models import RunRequest
from pib.runtime.policy import fingerprint


class ConversationFeedback:
    def __init__(self, service: Any, dispatcher: Any, finance: Any) -> None:
        self.service, self.dispatcher, self.finance = service, dispatcher, finance

    async def check_cardinality(self, principal: Principal) -> None:
        limits = getattr(getattr(self.finance, "binding", None), "operating_limits", None)
        maximum = limits.max_feedback_origins if limits else 20
        async with self.service.repository.database.transaction() as cx:
            count = await (
                await cx.execute(
                    "SELECT count(*) AS total FROM pii.feedback_learning_origins "
                    "WHERE owner_scope=%s",
                    (owner_scope(principal),),
                )
            ).fetchone()
        if count is None or count["total"] > maximum:
            raise KnowledgeDenied("Feedback origins exceed admitted operating limits")
        if limits:
            from pib.adapters.postgres.user_knowledge import PostgresUserKnowledgeRepository

            narratives = await PostgresUserKnowledgeRepository(
                self.service.repository.database
            ).list_active(principal)
            if len(narratives) > limits.max_active_narratives:
                raise KnowledgeDenied("Existing narratives exceed admitted operating limits")

    async def source_check(self, principal: Principal, feedback_ref: str) -> None:
        """Historical eligibility does not transfer financial sponsorship."""
        async with self.service.repository.database.transaction() as cx:
            row = await (
                await cx.execute(
                    "SELECT turn_ref FROM pii.conversation_feedback_bindings "
                    "WHERE owner_scope=%s AND feedback_ref=%s",
                    (owner_scope(principal), feedback_ref),
                )
            ).fetchone()
        if row:
            await self.service.revalidate(principal, row["turn_ref"])

    async def sponsor(self, principal: Principal, feedback_ref: str) -> None:
        async with self.service.repository.database.transaction() as cx:
            row = await (
                await cx.execute(
                    "SELECT turn_ref FROM pii.conversation_feedback_bindings "
                    "WHERE owner_scope=%s AND feedback_ref=%s",
                    (owner_scope(principal), feedback_ref),
                )
            ).fetchone()
        if row is None:
            raise KnowledgeDenied("Feedback origin is outside the admitted conversation activity")
        if row:
            await self.check_cardinality(principal)
            await self.service.revalidate(principal, row["turn_ref"])
            if await self.finance.settled(principal, row["turn_ref"]):
                raise KnowledgeDenied("Settled conversation activity cannot sponsor new work")
            await self.finance.check(principal, row["turn_ref"])

    async def learning_guard(self, record: Any) -> None:
        from pib.adapters.postgres.user_knowledge import PostgresUserKnowledgeRepository
        from pib.identity.models import AuthorizationRequest

        repo = PostgresUserKnowledgeRepository(self.service.repository.database)
        controls = await repo.controls(record.principal)
        allowed = await self.dispatcher.sources.authorization.authorize(
            AuthorizationRequest(
                principal=record.principal,
                action="pii.knowledge.learn",
                resource_ref="knowledge:owner",
            )
        )
        if (
            not controls.learning_enabled
            or not allowed.allowed
            or await repo.generation(record.principal)
            != record.working_state.get("expected_generation")
            or not await self.service.restore.verify()
        ):
            raise KnowledgeDenied("Conversation learning consent/generation unavailable")
        refs = tuple(str(ref) for ref in record.working_state.get("evidence_refs", []))
        governed = await self.dispatcher.sources.feedback_refs(record.principal, refs)
        if not governed or set(governed) != set(refs):
            raise KnowledgeDenied("Only admitted conversation feedback learning is funded")
        from pib.adapters.postgres.learning_evidence import PostgresLearningEvidence

        # Only the initiating event funds work. Inherited narrative dependencies
        # are checked below without reviving their settled allowances.
        evidence = await PostgresLearningEvidence(self.service.repository.database).resolve(
            record.principal, refs
        )
        for item in evidence:
            await self.sponsor(record.principal, item.source_ref)
        await self.dispatcher.sources.check_evidence(record.principal, refs)

    async def admit(self, principal: Principal, turn_ref: str) -> tuple[str, str | None]:
        work = await self.service.repository.execution(principal, turn_ref)
        if work["mode"] != "FEEDBACK":
            return "DENIED", None
        if self.dispatcher is None:
            return "UNSUPPORTED", None
        ref = "atf_" + fingerprint([owner_scope(principal), turn_ref])[:32]
        # Bound inherited C5 contexts before any paid minimization. Existing C5
        # retains its own semantic/mutation authority and corpus limits unchanged.
        try:
            await self.check_cardinality(principal)
        except KnowledgeDenied:
            return "UNSUPPORTED", None
        await self.sponsor(principal, ref)
        try:
            await self.dispatcher.sources.require_adaptation(principal, ref)
        except KnowledgeDenied:
            return "CAPTURED", ref
        status = await self.dispatcher.admit(principal, ref)
        return ("PENDING" if status == "DISPATCHED" else "DENIED"), ref

    async def project(self, principal: Principal, turn_ref: str) -> dict[str, Any] | None:
        async with self.service.repository.database.transaction() as cx:
            row = await (
                await cx.execute(
                    "SELECT feedback_ref FROM pii.conversation_feedback_bindings "
                    "WHERE owner_scope=%s AND turn_ref=%s",
                    (owner_scope(principal), turn_ref),
                )
            ).fetchone()
        if row is None:
            return None
        if self.dispatcher is None:
            return {
                "state": "CAPTURED",
                "effects": [],
                "message": "Feedback recorded. Learning integration is unavailable.",
            }
        ref = row["feedback_ref"]
        async with self.service.repository.database.transaction() as cx:
            admitted = await (
                await cx.execute(
                    "SELECT request FROM pii.feedback_dispatches WHERE "
                    "owner_scope=%s AND feedback_ref=%s",
                    (owner_scope(principal), ref),
                )
            ).fetchone()
        if not admitted:
            return {"state": "CAPTURED", "effects": []}
        # Terminal status is authoritative; it never proves a learning commit.
        status = await self.dispatcher.runtime.status(
            RunRequest(
                principal=principal,
                agent_run_id=admitted["request"]["agent_run_id"],
            )
        )
        if status.status not in {"COMPLETED", "FAILED", "CANCELLED"}:
            return {"state": status.status, "effects": []}
        if await self.finance.settled(principal, turn_ref):
            async with self.service.repository.database.transaction() as cx:
                rows = await (
                    await cx.execute(
                        "SELECT DISTINCT ON(position) status FROM pii.feedback_effect_outcomes "
                        "WHERE owner_scope=%s AND feedback_ref=%s ORDER BY position,version DESC",
                        (owner_scope(principal), ref),
                    )
                ).fetchall()
            return {
                "state": status.status,
                "effects": [
                    {"owner": "Existing feedback capability", "status": r["status"]} for r in rows
                ],
            }
        effects = await self.dispatcher.effects.reconcile(principal, ref)
        terminal = not any(e.status in {"PENDING", "DISPATCHED"} for e in effects)
        if terminal:
            await settle_activity(self.service, self.finance, principal, turn_ref)
        return {
            "state": status.status,
            "effects": [{"owner": e.owner, "status": e.status} for e in effects],
        }
