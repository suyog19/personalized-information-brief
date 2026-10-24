"""Version-fenced, owner-bounded World Knowledge on the existing PostgreSQL stack."""

from datetime import datetime
from typing import Literal

from psycopg.types.json import Jsonb

from pib.adapters.postgres.capabilities import PostgresCapabilities
from pib.adapters.postgres.database import Database, owner_scope
from pib.adapters.postgres.research import Connection, locked_run, retained_run
from pib.core.errors import ErrorCategory
from pib.core.research_review import ResearchCompletion
from pib.core.world import (
    WorldQuery,
    WorldRevision,
    WorldSource,
    allocated_world_refs,
    validate_world_proposal,
)
from pib.identity.models import Principal
from pib.persistence.research_execution import utc_now
from pib.runtime.policy import fail, fingerprint


async def context_rows(cx: Connection, scope: str, context: tuple[WorldRevision, ...]) -> None:
    for item in context:
        row = await (
            await cx.execute(
                "SELECT body FROM pii.world_revisions WHERE owner_scope=%s "
                "AND identity_ref=%s AND revision=%s",
                (scope, item.update.identity_ref, item.revision),
            )
        ).fetchone()
        if row is None or row["body"] != item.model_dump(mode="json"):
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "WORLD_CONTEXT_UNAVAILABLE")
        if item.expires_at <= utc_now():
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "WORLD_CONTEXT_EXPIRED")
        for ref in sorted(set(item.source_run_refs)):
            await retained_run(cx, scope, ref)
            expired = await (
                await cx.execute(
                    "SELECT 1 FROM pii.research_source_permits WHERE owner_scope=%s AND run_ref=%s "
                    "AND (body->>'expires_at')::timestamptz<=clock_timestamp() LIMIT 1",
                    (scope, ref),
                )
            ).fetchone()
            if expired:
                raise fail(ErrorCategory.AUTHORIZATION_DENIED, "WORLD_SOURCE_EXPIRED")


async def commit_world(
    cx: Connection,
    scope: str,
    run_ref: str,
    completion: ResearchCompletion,
    *,
    continuity_epoch: int | None = None,
) -> Literal["COMMITTED", "CONFLICT", "WITHHELD"] | None:
    """Same transaction as research completion. Conflicts never partially commit a batch."""
    proposal = completion.proposal.world_knowledge
    if proposal is None:
        return None
    if any(
        u.expected_version == 0 and u.identity_ref not in allocated_world_refs(run_ref)
        for u in proposal.updates
    ):
        raise ValueError("new world identity was not allocated by the application")
    digest = fingerprint(proposal.model_dump(mode="json"))
    settings = await PostgresCapabilities.in_transaction(cx, fence=True)
    await cx.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s,0))", (scope + ":world",))
    prior = await (
        await cx.execute(
            "SELECT fingerprint,status FROM pii.world_commits WHERE owner_scope=%s AND run_ref=%s",
            (scope, run_ref),
        )
    ).fetchone()
    if prior:
        if prior["fingerprint"] != digest:
            raise fail(ErrorCategory.CONCURRENCY_CONFLICT, "WORLD_REPLAY_CONFLICT")
        return prior["status"]  # type: ignore[no-any-return]
    status: Literal["COMMITTED", "CONFLICT", "WITHHELD"] = (
        "WITHHELD"
        if completion.disposition == "WITHHELD" or not settings.enable_world_knowledge
        else "COMMITTED"
    )
    if status == "COMMITTED":
        if completion.review.assessment_version not in {
            "independent-research-review-v0.3",
            "independent-research-review-v0.4",
            "independent-research-review-v0.5",
            "independent-research-review-v0.6",
            "independent-research-review-v0.7",
        }:
            raise ValueError("world knowledge lacks independent review")
        await context_rows(cx, scope, proposal.context)
        bindings = await (
            await cx.execute(
                "SELECT source_run_ref FROM pii.world_dependencies "
                "WHERE owner_scope=%s AND consumer_run_ref=%s",
                (scope, run_ref),
            )
        ).fetchall()
        required = {ref for item in proposal.context for ref in item.source_run_refs}
        if not required.issubset({x["source_run_ref"] for x in bindings}):
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "WORLD_CONTEXT_NOT_ADMITTED")
        observations = await (
            await cx.execute(
                "SELECT observation_ref FROM pii.research_observations "
                "WHERE owner_scope=%s AND run_ref=%s",
                (scope, run_ref),
            )
        ).fetchall()
        validate_world_proposal(
            proposal, {x["observation_ref"] for x in observations}, proposal.context
        )
        if continuity_epoch is not None:
            row = await (
                await cx.execute(
                    "SELECT revision FROM pii.world_continuity_epochs WHERE owner_scope=%s",
                    (scope,),
                )
            ).fetchone()
            if (row["revision"] if row else 0) != continuity_epoch:
                status = "CONFLICT"
        for update in proposal.updates:
            current = await (
                await cx.execute(
                    "SELECT revision FROM pii.world_versions WHERE owner_scope=%s "
                    "AND identity_ref=%s ORDER BY revision DESC LIMIT 1",
                    (scope, update.identity_ref),
                )
            ).fetchone()
            if (current["revision"] if current else 0) != update.expected_version:
                status = "CONFLICT"
        if status == "COMMITTED" and proposal.updates:
            storage = await retained_run(cx, scope, run_ref)
            launch = await (
                await cx.execute(
                    "SELECT body->'program' AS program FROM pii.research_launches "
                    "WHERE owner_scope=%s AND run_ref=%s",
                    (scope, run_ref),
                )
            ).fetchone()
            if not launch:
                raise fail(ErrorCategory.AUTHORIZATION_DENIED, "WORLD_PROGRAM_UNAVAILABLE")
            permitted = await (
                await cx.execute(
                    "SELECT min((body->>'expires_at')::timestamptz) AS deadline "
                    "FROM pii.research_source_permits WHERE owner_scope=%s AND run_ref=%s",
                    (scope, run_ref),
                )
            ).fetchone()
            if not permitted or not permitted["deadline"]:
                raise ValueError("world evidence lacks retained permits")
            deadline: datetime = min(
                storage["expires_at"],
                permitted["deadline"],
                datetime.fromisoformat(launch["program"]["expires_at"]),
            )
            source_rows = await (
                await cx.execute(
                    "SELECT o.body,p.body AS permit FROM pii.research_observations o "
                    "JOIN pii.research_source_permits p USING(owner_scope,run_ref,observation_ref) "
                    "WHERE o.owner_scope=%s AND o.run_ref=%s",
                    (scope, run_ref),
                )
            ).fetchall()
            dependencies = await (
                await cx.execute(
                    "SELECT source_run_ref,expires_at FROM pii.world_dependencies "
                    "WHERE owner_scope=%s AND consumer_run_ref=%s",
                    (scope, run_ref),
                )
            ).fetchall()
            runs = tuple(sorted({run_ref, *(x["source_run_ref"] for x in dependencies)}))
            if len(runs) > 100:
                raise ValueError("world lineage exceeds bound")
            deadline = min([deadline, *(x["expires_at"] for x in dependencies)])
            for update in proposal.updates:
                revision = WorldRevision(
                    update=update,
                    revision=update.expected_version + 1,
                    run_ref=run_ref,
                    source_run_refs=runs,
                    recorded_at=utc_now(),
                    observed_at=completion.proposal.outcome.evaluated_at,
                    expires_at=deadline,
                    review_ref=completion.review.assessment_ref,
                    sources=tuple(
                        WorldSource(
                            observation_ref=x["body"]["observation_ref"],
                            source_url=x["body"]["source_url"],
                            observed_at=x["body"]["retrieved_at"],
                            origin_ref=x["permit"]["rights_ref"],
                            attribution=x["permit"].get("attribution_notice")
                            or "Attribution unavailable",
                            license_url=x["permit"].get("license_url"),
                        )
                        for x in source_rows
                        if x["body"]["observation_ref"] in update.evidence_refs
                    ),
                )
                await cx.execute(
                    "INSERT INTO pii.world_revisions VALUES(%s,%s,%s,%s,%s,%s)",
                    (
                        scope,
                        update.identity_ref,
                        revision.revision,
                        run_ref,
                        update.kind,
                        Jsonb(revision.model_dump(mode="json")),
                    ),
                )
    await cx.execute(
        "INSERT INTO pii.world_commits VALUES(%s,%s,%s,%s)", (scope, run_ref, digest, status)
    )
    return status


class PostgresWorldRepository:
    async def continuity_epoch(self, principal: Principal) -> int:
        async with self.database.transaction() as cx:
            row = await (
                await cx.execute(
                    "SELECT revision FROM pii.world_continuity_epochs WHERE owner_scope=%s",
                    (owner_scope(principal),),
                )
            ).fetchone()
        return int(row["revision"]) if row else 0

    async def continuity_identities(
        self,
        principal: Principal,
        source_runs: tuple[str, ...],
        *,
        include_relationships: bool = False,
    ) -> tuple[str, ...]:
        if len(source_runs) > 3:
            raise ValueError("continuity history exceeds bound")
        async with self.database.transaction() as cx:
            rows = await (
                await cx.execute(
                    "SELECT body FROM pii.world_revisions WHERE owner_scope=%s AND run_ref=ANY(%s) "
                    "ORDER BY run_ref,identity_ref,revision LIMIT 37",
                    (owner_scope(principal), list(source_runs)),
                )
            ).fetchall()
        identities = set()
        for row in rows:
            update = WorldRevision.model_validate(row["body"]).update
            if update.kind == "SIGNAL":
                identities.add(update.identity_ref)
            if include_relationships and update.kind == "RELATIONSHIP":
                identities.add(update.identity_ref)
                identities.update(link.target_ref for link in update.links)
            if update.kind == "EVENT":
                identities.add(update.identity_ref)
                identities.update(
                    link.target_ref for link in update.links if link.relation == "PART_OF"
                )
        if len(rows) > 36 or len(identities) > 12:
            raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "WORLD_CONTINUITY_BOUND")
        return tuple(sorted(identities))

    def __init__(self, database: Database) -> None:
        self.database = database

    async def find(
        self,
        principal: Principal,
        query: WorldQuery,
        *,
        candidate_limit: int | None = None,
        related_to_refs: tuple[str, ...] = (),
    ) -> tuple[WorldRevision, ...]:
        query = WorldQuery.model_validate_json(query.model_dump_json())
        if candidate_limit is not None and not 1 <= candidate_limit <= 65:
            raise ValueError("world candidate window exceeds bound")
        if len(related_to_refs) > 12:
            raise ValueError("relationship seed context exceeds bound")
        scope = owner_scope(principal)
        async with self.database.transaction() as cx:
            rows = await (
                await cx.execute(
                    "WITH search AS (SELECT %s='' AS all_records, "
                    "to_tsquery('simple',(SELECT string_agg(quote_literal(term),' | ') "
                    "FROM unnest(tsvector_to_array(to_tsvector('simple',%s))) AS term)) AS terms), "
                    "candidates AS (SELECT w.*,to_tsvector('simple', "
                    "(w.body->'update'->>'title')||' '||"
                    "(w.body->'update'->>'understanding')||' '||"
                    "(w.body->'update'->'aliases')::text) AS search_document,"
                    "row_number() OVER (PARTITION BY identity_ref "
                    "ORDER BY revision DESC) AS rank FROM pii.world_revisions w "
                    "WHERE owner_scope=%s AND (%s::timestamptz IS NULL OR "
                    "(body->>'recorded_at')::timestamptz<=%s)) "
                    "SELECT w.body FROM candidates w CROSS JOIN search JOIN pii.research_runs r "
                    "ON r.owner_scope=w.owner_scope AND r.run_ref=w.run_ref "
                    "WHERE (%s OR (rank=1 AND w.revision=(SELECT max(v.revision) "
                    "FROM pii.world_versions v "
                    "WHERE v.owner_scope=w.owner_scope AND v.identity_ref=w.identity_ref "
                    "AND (%s::timestamptz IS NULL OR v.recorded_at<=%s)))) "
                    "AND r.revoked_at IS NULL AND r.expires_at>now() "
                    "AND (w.body->>'expires_at')::timestamptz>now() "
                    "AND pii.world_context_live(w.owner_scope,w.run_ref) "
                    "AND (search.all_records OR w.search_document @@ search.terms) "
                    "AND (%s::text[]='{}' OR identity_ref=ANY(%s)) "
                    "AND (%s::text[]='{}' OR kind=ANY(%s)) "
                    "AND (%s::text IS NULL OR EXISTS(SELECT 1 FROM "
                    "jsonb_array_elements(w.body->'update'->'links') l WHERE l->>'target_ref'=%s)) "
                    "AND (%s::text[]='{}' OR EXISTS(SELECT 1 FROM "
                    "jsonb_array_elements(w.body->'update'->'links') l "
                    "WHERE l->>'target_ref'=ANY(%s))) "
                    "AND (NOT %s OR ((w.body->'update'->>'revalidate_after')::timestamptz>now() "
                    "AND w.body->'update'->>'status'='CURRENT')) "
                    "AND (%s::timestamptz IS NULL OR "
                    "(w.body->'update'->'temporal'->>'state'='EFFECTIVE' "
                    "AND (w.body->'update'->'temporal'->>'effective_from')::timestamptz<=%s "
                    "AND (w.body->'update'->'temporal'->>'effective_until' IS NULL OR "
                    "(w.body->'update'->'temporal'->>'effective_until')::timestamptz>%s))) "
                    "ORDER BY ts_rank_cd(w.search_document,search.terms) DESC NULLS LAST,"
                    "(w.body->>'recorded_at')::timestamptz DESC,"
                    "identity_ref,revision DESC LIMIT %s",
                    (
                        query.text,
                        query.text,
                        scope,
                        query.recorded_before,
                        query.recorded_before,
                        query.include_history,
                        query.recorded_before,
                        query.recorded_before,
                        list(query.identity_refs),
                        list(query.identity_refs),
                        list(query.kinds),
                        list(query.kinds),
                        query.related_to,
                        query.related_to,
                        list(related_to_refs),
                        list(related_to_refs),
                        query.require_fresh,
                        query.effective_at,
                        query.effective_at,
                        query.effective_at,
                        candidate_limit if candidate_limit is not None else query.limit,
                    ),
                )
            ).fetchall()
            values = tuple(WorldRevision.model_validate(x["body"]) for x in rows)
        return values

    async def validate_context(
        self, principal: Principal, context: tuple[WorldRevision, ...]
    ) -> None:
        if len(context) > 12:
            raise ValueError("world context exceeds bound")
        async with self.database.transaction() as cx:
            await context_rows(cx, owner_scope(principal), context)

    async def tracking_ref(self, principal: Principal, run_ref: str) -> str:
        async with self.database.transaction() as cx:
            return str((await retained_run(cx, owner_scope(principal), run_ref))["tracking_ref"])

    async def source_runs(self, principal: Principal, run_ref: str) -> tuple[str, ...]:
        async with self.database.transaction() as cx:
            rows = await (
                await cx.execute(
                    "SELECT source_run_ref FROM pii.world_dependencies "
                    "WHERE owner_scope=%s AND consumer_run_ref=%s ORDER BY source_run_ref",
                    (owner_scope(principal), run_ref),
                )
            ).fetchall()
        if len(rows) > 100:
            raise ValueError("world dependency bound exceeded")
        return tuple(x["source_run_ref"] for x in rows)

    async def bind(
        self, principal: Principal, run_ref: str, context: tuple[WorldRevision, ...]
    ) -> None:
        scope = owner_scope(principal)
        async with self.database.transaction() as cx:
            if not (
                await PostgresCapabilities.in_transaction(cx, fence=True)
            ).enable_world_knowledge:
                raise fail(ErrorCategory.AUTHORIZATION_DENIED, "WORLD_KNOWLEDGE_DISABLED")
            await cx.execute(
                "SELECT pg_advisory_xact_lock(hashtextextended(%s,0))", (scope + ":world",)
            )
            consumer = await locked_run(cx, scope, run_ref)
            finalized = await (
                await cx.execute(
                    "SELECT 1 FROM pii.research_completions WHERE owner_scope=%s AND run_ref=%s",
                    (scope, run_ref),
                )
            ).fetchone()
            if consumer["published_at"] is not None or finalized:
                raise fail(ErrorCategory.INVALID_OPERATION, "WORLD_CONSUMER_FINALIZED")
            launch = await (
                await cx.execute(
                    "SELECT 1 FROM pii.research_launches WHERE owner_scope=%s AND run_ref=%s",
                    (scope, run_ref),
                )
            ).fetchone()
            if not launch:
                raise fail(ErrorCategory.AUTHORIZATION_DENIED, "WORLD_PROGRAM_UNAVAILABLE")
            await context_rows(cx, scope, context)
            existing = await (
                await cx.execute(
                    "SELECT source_run_ref FROM pii.world_dependencies "
                    "WHERE owner_scope=%s AND consumer_run_ref=%s",
                    (scope, run_ref),
                )
            ).fetchall()
            sources = {x["source_run_ref"] for x in existing}
            sources.update(ref for item in context for ref in item.source_run_refs)
            if len(sources - {run_ref}) > 100:
                raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "WORLD_LINEAGE_BOUND")
            for item in context:
                for ref in sorted(set(item.source_run_refs) - {run_ref}):
                    await cx.execute(
                        "INSERT INTO pii.world_dependencies VALUES(%s,%s,%s,%s) "
                        "ON CONFLICT DO NOTHING",
                        (scope, run_ref, ref, item.expires_at),
                    )
