"""Generation-bound private traces; no user knowledge or factual output duplication."""

from typing import Any

from psycopg.types.json import Jsonb

from pib.adapters.postgres.capabilities import PostgresCapabilities
from pib.adapters.postgres.database import Database, owner_scope
from pib.core.errors import ErrorCategory
from pib.identity.models import Principal
from pib.memory.personalization import AdvisoryContext, PersonalizationPort
from pib.persistence.research_execution import ResearchLaunch
from pib.runtime.policy import fail, fingerprint

PRIVATE_STATE_FIELDS = ("history", "objections", "candidates")


class PostgresPersonalResearch:
    def __init__(
        self, database: Database, personalization: PersonalizationPort | None = None
    ) -> None:
        self.database = database
        self.personalization = personalization

    async def authorized_check(self, principal: Principal, run_ref: str) -> None:
        async with self.database.transaction() as cx:
            row = await (
                await cx.execute(
                    "SELECT tracking_ref FROM pii.personal_research_bindings "
                    "WHERE owner_scope=%s AND run_ref=%s",
                    (owner_scope(principal), run_ref),
                )
            ).fetchone()
        if row is None or self.personalization is None:
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "PERSONAL_RESEARCH_ACCESS_UNAVAILABLE")
        context = await self.personalization.retrieve(principal, row["tracking_ref"], "research")
        if not await self.personalization.revalidate(principal, context):
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "PERSONAL_RESEARCH_ACCESS_REVOKED")
        await self.check(principal, run_ref, context)

    async def bind(
        self,
        principal: Principal,
        launch: ResearchLaunch,
        context: AdvisoryContext,
    ) -> None:
        if (
            not launch.program.personalization_approval_ref
            or context.task_ref != (launch.admission.tracking_ref)
            or context.purpose != "research"
            or (
                context.narratives
                and (
                    context.generation is None
                    or context.snapshot_ref is None
                    or context.outcome != "AVAILABLE"
                )
            )
        ):
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "PERSONAL_RESEARCH_NOT_ADMITTED")
        scope, run = owner_scope(principal), launch.admission.run_ref
        payload = context.model_payload()
        digest = fingerprint(payload)
        async with self.database.transaction() as cx:
            settings = await PostgresCapabilities.in_transaction(cx, fence=True)
            if not settings.enable_personalized_research:
                raise fail(ErrorCategory.AUTHORIZATION_DENIED, "PERSONALIZED_RESEARCH_DISABLED")
            if context.generation is not None:
                current = await (
                    await cx.execute(
                        "SELECT g.generation,c.personalization_enabled FROM "
                        "pii.user_knowledge_generations g JOIN pii.user_knowledge_controls c "
                        "USING(tenant_scope,owner_scope) WHERE g.owner_scope=%s FOR UPDATE OF g",
                        (scope,),
                    )
                ).fetchone()
                if (
                    not current
                    or current["generation"] != context.generation
                    or not (current["personalization_enabled"])
                ):
                    raise fail(ErrorCategory.CONCURRENCY_CONFLICT, "PERSONAL_RESEARCH_STALE")
            await cx.execute(
                "INSERT INTO pii.personal_research_bindings VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s) "
                "ON CONFLICT DO NOTHING",
                (
                    scope,
                    run,
                    launch.start.agent_run_id,
                    launch.admission.tracking_ref,
                    context.generation,
                    context.snapshot_ref,
                    digest,
                    Jsonb(sorted({ref for n in context.narratives for ref in n.evidence_refs})),
                    launch.program.expires_at,
                ),
            )
            row = await (
                await cx.execute(
                    "SELECT context_fingerprint FROM pii.personal_research_bindings "
                    "WHERE owner_scope=%s AND run_ref=%s",
                    (scope, run),
                )
            ).fetchone()
            if not row or row["context_fingerprint"] != digest:
                raise fail(ErrorCategory.CONCURRENCY_CONFLICT, "PERSONAL_RESEARCH_CONTEXT_CHANGED")

    async def check(
        self,
        principal: Principal,
        run_ref: str,
        context: AdvisoryContext,
    ) -> None:
        async with self.database.transaction() as cx:
            row = await (
                await cx.execute(
                    "SELECT context_fingerprint,"
                    "pii.personal_research_live(owner_scope,run_ref) AS live "
                    "FROM pii.personal_research_bindings WHERE owner_scope=%s AND run_ref=%s",
                    (owner_scope(principal), run_ref),
                )
            ).fetchone()
        if (
            not row
            or not row["live"]
            or row["context_fingerprint"] != fingerprint(context.model_payload())
        ):
            raise fail(ErrorCategory.CONCURRENCY_CONFLICT, "PERSONAL_RESEARCH_CONTEXT_CHANGED")

    async def restore(
        self,
        principal: Principal,
        working: dict[str, Any],
    ) -> dict[str, Any]:
        ref = working.get("personal_state_ref")
        if ref is None:
            return dict(working)
        await self.authorized_check(principal, str(working["run_ref"]))
        async with self.database.transaction() as cx:
            row = await (
                await cx.execute(
                    "SELECT body FROM pii.personal_research_state WHERE owner_scope=%s "
                    "AND run_ref=%s AND state_ref=%s "
                    "AND pii.personal_research_live(owner_scope,run_ref)",
                    (owner_scope(principal), working["run_ref"], ref),
                )
            ).fetchone()
        if not row:
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "PRIVATE_RESEARCH_STATE_UNAVAILABLE")
        await self.authorized_check(principal, str(working["run_ref"]))
        return {**working, **row["body"]}

    async def checkpoint(
        self,
        principal: Principal,
        working: dict[str, Any],
    ) -> dict[str, Any]:
        private = {key: working[key] for key in PRIVATE_STATE_FIELDS if key in working}
        await self.authorized_check(principal, str(working["run_ref"]))
        public = {key: value for key, value in working.items() if key not in PRIVATE_STATE_FIELDS}
        ref = "personal-state:" + fingerprint([working["run_ref"], private])
        async with self.database.transaction() as cx:
            settings = await PostgresCapabilities.in_transaction(cx, fence=True)
            if not settings.enable_personalized_research:
                raise fail(ErrorCategory.AUTHORIZATION_DENIED, "PERSONALIZED_RESEARCH_DISABLED")
            row = await (
                await cx.execute(
                    "SELECT pii.personal_research_live(%s,%s) AS live",
                    (owner_scope(principal), working["run_ref"]),
                )
            ).fetchone()
            if not row or not row["live"]:
                raise fail(ErrorCategory.AUTHORIZATION_DENIED, "PRIVATE_RESEARCH_STATE_STALE")
            await cx.execute(
                "INSERT INTO pii.personal_research_state VALUES (%s,%s,%s,%s) "
                "ON CONFLICT DO NOTHING",
                (owner_scope(principal), working["run_ref"], ref, Jsonb(private)),
            )
        return {**public, "personal_state_ref": ref}
