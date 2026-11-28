"""Owner-scoped attention persistence; narrative bodies are privately purgeable."""

from datetime import UTC, datetime
from typing import cast

from psycopg.types.json import Jsonb

from pib.adapters.postgres.capabilities import PostgresCapabilities
from pib.adapters.postgres.database import Database, owner_scope
from pib.adapters.postgres.research import Connection, locked_run
from pib.application.capabilities import CapabilitySettings
from pib.application.models import TrackingRecord
from pib.core.attention import (
    AttentionCommitment,
    AttentionContext,
    AttentionDecision,
    AttentionFeedback,
    Exposure,
    attention_selection,
    candidate_ref,
    effective_attention_policy,
    fingerprint,
    validate_attention_decision,
)
from pib.core.brief_selection import BriefSelection
from pib.core.errors import ErrorCategory
from pib.core.research import CanonicalIntentLink
from pib.identity.models import Principal
from pib.memory.research_privacy import contains_research_secret_or_payment_data
from pib.persistence.research_execution import ResearchProgram
from pib.runtime.policy import fail


def require_context_capabilities(settings: CapabilitySettings, context: AttentionContext) -> None:
    if not settings.enable_attention_intelligence:
        raise fail(ErrorCategory.AUTHORIZATION_DENIED, "ATTENTION_INTELLIGENCE_DISABLED")
    if (
        any(n.advisory is not None for n in context.needs)
        and not settings.enable_personalized_research
    ):
        raise fail(ErrorCategory.AUTHORIZATION_DENIED, "PERSONALIZED_RESEARCH_DISABLED")
    if context.committed_world and not settings.enable_world_knowledge:
        raise fail(ErrorCategory.AUTHORIZATION_DENIED, "WORLD_KNOWLEDGE_DISABLED")
    if context.feedback and not settings.enable_feedback_adaptation:
        raise fail(ErrorCategory.AUTHORIZATION_DENIED, "FEEDBACK_ADAPTATION_DISABLED")


async def require_feedback_context(cx: Connection, scope: str, refs: tuple[str, ...]) -> None:
    for ref in refs:
        row = await (
            await cx.execute("SELECT pii.feedback_adaptation_admitted(%s,%s) AS live", (scope, ref))
        ).fetchone()
        if not row or not row["live"]:
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "FEEDBACK_ADAPTATION_DISABLED")


async def _epoch(cx: Connection, scope: str) -> int:
    await cx.execute(
        "INSERT INTO pii.attention_epochs VALUES(%s,0) ON CONFLICT DO NOTHING", (scope,)
    )
    row = await (
        await cx.execute(
            "SELECT epoch FROM pii.attention_epochs WHERE owner_scope=%s FOR UPDATE", (scope,)
        )
    ).fetchone()
    assert row is not None
    return int(row["epoch"])


async def _live(cx: Connection, scope: str, decision_ref: str) -> None:
    row = await (
        await cx.execute("SELECT pii.attention_live(%s,%s) AS live", (scope, decision_ref))
    ).fetchone()
    if not row or not row["live"]:
        raise ValueError("attention dependencies unavailable")


async def _lock_dependencies(cx: Connection, scope: str, decision_ref: str) -> None:
    deps = await (
        await cx.execute(
            "SELECT * FROM pii.attention_dependencies WHERE owner_scope=%s AND decision_ref=%s "
            "ORDER BY tracking_ref,run_ref",
            (scope, decision_ref),
        )
    ).fetchall()
    if not deps:
        raise ValueError("attention dependencies missing")
    for dep in deps:
        await locked_run(cx, scope, dep["run_ref"])
    if any(d["generation"] is not None for d in deps):
        await cx.execute(
            "SELECT generation FROM pii.user_knowledge_generations WHERE owner_scope=%s FOR UPDATE",
            (scope,),
        )
    await _live(cx, scope, decision_ref)


class PostgresAttentionRepository:
    def __init__(self, database: Database) -> None:
        self.database = database

    async def pending_records(self, after: str) -> tuple[TrackingRecord, ...]:
        async with self.database.transaction() as cx:
            rows = await (
                await cx.execute(
                    "SELECT t.owner_scope,t.record FROM pii.tracking t WHERE t.removed_at IS NULL "
                    "AND t.id>%s AND EXISTS(SELECT 1 FROM pii.attention_transitions c "
                    "WHERE c.owner_scope=t.owner_scope AND c.body->>'tracking_ref'=t.id "
                    "AND c.body->>'state' IN ('OPEN','BLOCKED') AND NOT EXISTS(SELECT 1 "
                    "FROM pii.attention_transitions n WHERE n.owner_scope=c.owner_scope "
                    "AND n.commitment_ref=c.commitment_ref AND n.version>c.version)) "
                    "ORDER BY t.id LIMIT 25",
                    (after,),
                )
            ).fetchall()
        records = tuple(TrackingRecord.model_validate(r["record"]) for r in rows)
        if any(
            owner_scope(record.start.principal) != row["owner_scope"]
            for record, row in zip(records, rows, strict=True)
        ):
            raise ValueError("attention maintenance owner binding differs")
        return records

    async def reconcile(
        self, principal: Principal, tracking_ref: str, *, permitted: bool = True
    ) -> None:
        """Unpaid lifecycle/due reconsideration; semantic renewal uses admitted Runtime work."""
        scope = owner_scope(principal)
        async with self.database.transaction() as cx:
            tracking = await (
                await cx.execute(
                    "SELECT record,removed_at FROM pii.tracking WHERE owner_scope=%s AND id=%s "
                    "FOR UPDATE",
                    (scope, tracking_ref),
                )
            ).fetchone()
            if tracking is None:
                return
            await _epoch(cx, scope)
            records = await (
                await cx.execute(
                    "SELECT DISTINCT ON(commitment_ref) body FROM pii.attention_transitions "
                    "WHERE owner_scope=%s AND body->>'tracking_ref'=%s ORDER BY "
                    "commitment_ref,version DESC",
                    (scope, tracking_ref),
                )
            ).fetchall()
            now = datetime.now(UTC)
            changed = False
            for record in records:
                c = AttentionCommitment.model_validate(record["body"])
                if c.state not in {"OPEN", "BLOCKED"}:
                    continue
                state, resolution = c.state, c.resolution
                if tracking["removed_at"] is not None:
                    state, resolution = "CANCELLED", "USER_CANCELLED"
                elif tracking["record"]["edit_token"] != c.edit_token:
                    state, resolution = "SUPERSEDED", "VERSION_CHANGED"
                elif now >= c.expires_at:
                    state, resolution = "EXPIRED", "EXPIRED"
                elif not permitted:
                    state, resolution = "BLOCKED", "RIGHTS_LOST"
                elif now >= c.reconsider_at:
                    state, resolution = "BLOCKED", "PENDING"
                if (state, resolution) != (c.state, c.resolution):
                    updated = AttentionCommitment.model_validate(
                        {
                            **c.model_dump(),
                            "version": c.version + 1,
                            "state": state,
                            "resolution": resolution,
                        }
                    )
                    await self._transition(cx, scope, updated)
                    changed = True
            if changed:
                await cx.execute(
                    "UPDATE pii.attention_epochs SET epoch=epoch+1 WHERE owner_scope=%s", (scope,)
                )

    async def private(
        self, principal: Principal, decision_ref: str
    ) -> tuple[AttentionDecision, tuple[tuple[str, str], ...]] | None:
        scope = owner_scope(principal)
        async with self.database.transaction() as cx:
            row = await (
                await cx.execute(
                    "SELECT p.body FROM pii.attention_private p WHERE p.owner_scope=%s "
                    "AND p.decision_ref=%s AND pii.attention_live(p.owner_scope,p.decision_ref)",
                    (scope, decision_ref),
                )
            ).fetchone()
            if row is None:
                return None
            await _lock_dependencies(cx, scope, decision_ref)
            deps = await (
                await cx.execute(
                    "SELECT tracking_ref,run_ref FROM pii.attention_dependencies "
                    "WHERE owner_scope=%s AND decision_ref=%s ORDER BY tracking_ref,run_ref",
                    (scope, decision_ref),
                )
            ).fetchall()
            return AttentionDecision.model_validate(row["body"]), tuple(
                (d["tracking_ref"], d["run_ref"]) for d in deps
            )

    async def deadline(self, principal: Principal, run_ref: str) -> datetime:
        scope = owner_scope(principal)
        async with self.database.transaction() as cx:
            row = await locked_run(cx, scope, run_ref)
            dates = await (
                await cx.execute(
                    "SELECT (body->'program'->>'expires_at')::timestamptz AS deadline "
                    "FROM pii.research_launches WHERE owner_scope=%s AND run_ref=%s",
                    (scope, run_ref),
                )
            ).fetchone()
            permits = await (
                await cx.execute(
                    "SELECT min((body->>'expires_at')::timestamptz) AS deadline FROM "
                    "pii.research_source_permits WHERE owner_scope=%s AND run_ref=%s",
                    (scope, run_ref),
                )
            ).fetchone()
            if not dates:
                raise ValueError("attention programme unavailable")
            inherited = await (
                await cx.execute(
                    "SELECT min(expires_at) AS deadline FROM pii.world_dependencies "
                    "WHERE owner_scope=%s AND consumer_run_ref=%s",
                    (scope, run_ref),
                )
            ).fetchone()
            return cast(
                datetime,
                min(
                    [
                        row["expires_at"],
                        dates["deadline"],
                        *([permits["deadline"]] if permits and permits["deadline"] else []),
                        *([inherited["deadline"]] if inherited and inherited["deadline"] else []),
                    ]
                ),
            )

    async def epoch(self, principal: Principal) -> int:
        async with self.database.transaction() as cx:
            return await _epoch(cx, owner_scope(principal))

    async def replay(
        self, principal: Principal, decision_ref: str, request_fingerprint: str
    ) -> AttentionDecision | None:
        scope = owner_scope(principal)
        async with self.database.transaction() as cx:
            row = await (
                await cx.execute(
                    "SELECT a.request_fingerprint,a.capability_dependencies,d.fingerprint,p.body "
                    "FROM pii.attention_admissions a "
                    "LEFT JOIN pii.attention_decisions d USING(owner_scope,decision_ref) "
                    "LEFT JOIN pii.attention_private p USING(owner_scope,decision_ref) "
                    "WHERE a.owner_scope=%s AND a.decision_ref=%s",
                    (scope, decision_ref),
                )
            ).fetchone()
            if row is None:
                return None
            if row["request_fingerprint"] != request_fingerprint:
                raise ValueError("attention idempotency conflict")
            await _lock_dependencies(cx, scope, decision_ref)
            if not row["fingerprint"]:
                return None
            if row["body"] is None:
                raise ValueError("private attention result unavailable; replay barrier retained")
            await require_feedback_context(
                cx, scope, tuple(row["capability_dependencies"].get("feedback_refs", []))
            )
            return AttentionDecision.model_validate(row["body"])

    async def history(
        self,
        principal: Principal,
        tracking_refs: tuple[str, ...],
        *,
        comparison_intent: CanonicalIntentLink | None = None,
    ) -> tuple[
        tuple[Exposure, ...], tuple[AttentionCommitment, ...], tuple[AttentionFeedback, ...]
    ]:
        scope = owner_scope(principal)
        intent = (
            comparison_intent.model_dump(mode="json") if comparison_intent is not None else None
        )
        async with self.database.transaction() as cx:
            rows = await (
                await cx.execute(
                    "SELECT b.body FROM pii.final_briefs b JOIN pii.tracking t "
                    "ON t.owner_scope=b.owner_scope AND t.id=b.tracking_ref "
                    "WHERE b.owner_scope=%s AND b.tracking_ref=ANY(%s) AND t.removed_at IS NULL "
                    "AND b.expires_at>clock_timestamp() AND NOT EXISTS(SELECT 1 FROM "
                    "pii.final_brief_revocations v WHERE v.owner_scope=b.owner_scope "
                    "AND v.brief_ref=b.brief_ref) ORDER BY b.published_at DESC LIMIT 60",
                    (scope, list(tracking_refs)),
                )
            ).fetchall()
            transitions = await (
                await cx.execute(
                    "SELECT * FROM (SELECT DISTINCT ON(commitment_ref) body FROM "
                    "pii.attention_transitions "
                    "WHERE owner_scope=%s AND body->>'tracking_ref'=ANY(%s) "
                    "ORDER BY commitment_ref,version DESC) c "
                    "WHERE body->>'state' IN ('OPEN','BLOCKED') "
                    "ORDER BY (body->>'reconsider_at')::timestamptz LIMIT 21",
                    (scope, list(tracking_refs)),
                )
            ).fetchall()
            feedback = await (
                await cx.execute(
                    "SELECT f.body FROM pii.attention_feedback f JOIN pii.research_runs r "
                    "USING(owner_scope,run_ref) WHERE f.owner_scope=%s AND r.tracking_ref=ANY(%s) "
                    "AND r.revoked_at IS NULL AND f.expires_at>clock_timestamp() "
                    "AND pii.feedback_adaptation_admitted(f.owner_scope,f.feedback_ref) "
                    "ORDER BY f.body->>'recorded_at' DESC LIMIT 20",
                    (scope, list(tracking_refs)),
                )
            ).fetchall()
        return (
            tuple(
                Exposure(
                    brief_ref=r["body"]["brief_ref"],
                    run_ref=r["body"]["run_ref"],
                    # Finding labels can be model-authored prose. Exposure is a
                    # publication receipt, not a second source-content read path.
                    finding_refs=tuple(
                        candidate_ref(r["body"]["run_ref"], f["finding_ref"])
                        for f in r["body"]["content"]["findings"]
                    ),
                    published_at=r["body"]["published_at"],
                    same_intent_version=r["body"]["intent"] == intent
                    if intent is not None
                    else None,
                )
                for r in rows
            ),
            tuple(AttentionCommitment.model_validate(r["body"]) for r in transitions),
            tuple(AttentionFeedback.model_validate(r["body"]) for r in feedback),
        )

    async def prepare(
        self,
        principal: Principal,
        context: AttentionContext,
        decision_ref: str,
        request_fingerprint: str,
        runtime_run_ref: str,
    ) -> None:
        context = AttentionContext.model_validate_json(context.model_dump_json())
        scope = owner_scope(principal)
        async with self.database.transaction() as cx:
            require_context_capabilities(
                await PostgresCapabilities.in_transaction(cx, fence=True), context
            )
            await require_feedback_context(
                cx, scope, tuple(f.feedback_ref for f in context.feedback)
            )
            need_runs = {n.brief.outcome.run_ref for n in context.needs}
            source_refs = (
                need_runs
                | {r for w in context.committed_world for r in w.source_run_refs}
                | {h.run_ref for h in context.historical_context}
            )
            if len(source_refs) > 103:
                raise ValueError("attention source lineage exceeds bound")
            ordered = await (
                await cx.execute(
                    "SELECT run_ref FROM pii.research_runs WHERE owner_scope=%s AND "
                    "run_ref=ANY(%s) "
                    "ORDER BY tracking_ref,run_ref",
                    (scope, sorted(source_refs)),
                )
            ).fetchall()
            if len(ordered) != len(source_refs):
                raise ValueError("attention source lineage unavailable")
            source_records = {}
            for source in ordered:
                source_records[source["run_ref"]] = await locked_run(cx, scope, source["run_ref"])
            world_sources = {
                ref: row for ref, row in source_records.items() if ref not in need_runs
            }
            if any(context.expires_at > row["expires_at"] for row in source_records.values()):
                raise ValueError("attention exceeds source lineage retention")
            for need in context.needs:
                row = source_records[need.brief.outcome.run_ref]
                if (
                    row["tracking_ref"],
                    row["edit_token"],
                    row["canonical_ref"],
                    row["canonical_version"],
                ) != (
                    need.tracking_ref,
                    need.edit_token,
                    need.brief.intent.canonical_ref,
                    need.brief.intent.canonical_version,
                ):
                    raise ValueError("attention intent binding stale")
                launch = await (
                    await cx.execute(
                        "SELECT body FROM pii.research_launches "
                        "WHERE owner_scope=%s AND run_ref=%s",
                        (scope, need.brief.outcome.run_ref),
                    )
                ).fetchone()
                if (
                    not launch
                    or not ResearchProgram.model_validate(
                        launch["body"]["program"]
                    ).execution_supported
                ):
                    raise ValueError("attention programme is unavailable or quarantined")
                deadlines = await (
                    await cx.execute(
                        "SELECT min((body->>'expires_at')::timestamptz) AS deadline FROM "
                        "pii.research_source_permits WHERE owner_scope=%s AND run_ref=%s",
                        (scope, need.brief.outcome.run_ref),
                    )
                ).fetchone()
                deadline = min(
                    row["expires_at"],
                    datetime.fromisoformat(launch["body"]["program"]["expires_at"]),
                )
                if deadlines and deadlines["deadline"]:
                    deadline = min(deadline, deadlines["deadline"])
                if context.expires_at > deadline:
                    raise ValueError("attention extends source/programme retention")
            owner = await (
                await cx.execute(
                    "SELECT owner_scope FROM pii.runs WHERE run_id=%s", (runtime_run_ref,)
                )
            ).fetchone()
            if not owner or owner["owner_scope"] != scope:
                raise ValueError("attention runtime owner differs")
            if await _epoch(cx, scope) != context.epoch:
                raise ValueError("attention context epoch stale")
            prior = await (
                await cx.execute(
                    "SELECT * FROM pii.attention_admissions "
                    "WHERE owner_scope=%s AND decision_ref=%s",
                    (scope, decision_ref),
                )
            ).fetchone()
            if prior:
                if (
                    prior["context_fingerprint"] != context.fingerprint
                    or prior["request_fingerprint"] != request_fingerprint
                ):
                    raise ValueError("attention admission conflict")
                await _lock_dependencies(cx, scope, decision_ref)
                return
            await cx.execute(
                "INSERT INTO pii.attention_admissions VALUES(%s,%s,%s,%s,%s,%s,%s,%s)",
                (
                    scope,
                    decision_ref,
                    request_fingerprint,
                    context.fingerprint,
                    context.epoch,
                    runtime_run_ref,
                    context.expires_at,
                    Jsonb(
                        {
                            "personal": any(n.advisory is not None for n in context.needs),
                            "world": bool(context.committed_world),
                            "feedback": bool(context.feedback),
                            "feedback_refs": [f.feedback_ref for f in context.feedback],
                        }
                    ),
                ),
            )
            for need in context.needs:
                generation = need.advisory.get("generation") if need.advisory else None
                await cx.execute(
                    "INSERT INTO pii.attention_dependencies VALUES(%s,%s,%s,%s,%s,%s)",
                    (
                        scope,
                        decision_ref,
                        need.brief.outcome.run_ref,
                        need.tracking_ref,
                        need.edit_token,
                        generation,
                    ),
                )
            for source_ref, source in world_sources.items():
                await cx.execute(
                    "INSERT INTO pii.attention_dependencies VALUES(%s,%s,%s,%s,%s,NULL)",
                    (scope, decision_ref, source_ref, source["tracking_ref"], source["edit_token"]),
                )
            await _lock_dependencies(cx, scope, decision_ref)

    async def revalidate(self, principal: Principal, decision_ref: str) -> None:
        async with self.database.transaction() as cx:
            await _lock_dependencies(cx, owner_scope(principal), decision_ref)

    async def commit(
        self, principal: Principal, context: AttentionContext, decision: AttentionDecision
    ) -> None:
        validate_attention_decision(context, decision)
        if contains_research_secret_or_payment_data(decision.model_dump(mode="json")):
            raise ValueError("private attention output violates technical privacy")
        scope, digest = owner_scope(principal), fingerprint(decision.model_dump(mode="json"))
        async with self.database.transaction() as cx:
            settings = await PostgresCapabilities.in_transaction(cx, fence=True)
            await _lock_dependencies(cx, scope, decision.decision_ref)
            epoch = await _epoch(cx, scope)
            admission = await (
                await cx.execute(
                    "SELECT context_fingerprint FROM pii.attention_admissions "
                    "WHERE owner_scope=%s AND decision_ref=%s",
                    (scope, decision.decision_ref),
                )
            ).fetchone()
            if not admission or admission["context_fingerprint"] != context.fingerprint:
                raise ValueError("attention commit lacks exact admission")
            prior = await (
                await cx.execute(
                    "SELECT fingerprint FROM pii.attention_decisions "
                    "WHERE owner_scope=%s AND decision_ref=%s",
                    (scope, decision.decision_ref),
                )
            ).fetchone()
            if prior:
                if prior["fingerprint"] != digest:
                    raise ValueError("attention decision conflict")
                return
            require_context_capabilities(settings, context)
            await require_feedback_context(
                cx, scope, tuple(f.feedback_ref for f in context.feedback)
            )
            if epoch != context.epoch:
                raise ValueError("concurrent attention context changed")
            controls = []
            for need in context.needs:
                selections = [
                    {"candidate_ref": ref, "action": item.action}
                    for item in decision.proposal.candidates
                    for ref, (n, finding) in context.candidates.items()
                    if ref == item.candidate_ref and n.need_ref == need.need_ref
                ]
                controls.append(
                    {
                        "need_ref": need.need_ref,
                        "tracking_ref": need.tracking_ref,
                        "run_ref": need.brief.outcome.run_ref,
                        "outcome_fingerprint": fingerprint(
                            need.brief.outcome.model_dump(mode="json")
                        ),
                        "selection": selections,
                        "selection_fingerprint": fingerprint(
                            attention_selection(need, decision).model_dump(mode="json")
                        ),
                        "communicate": next(
                            n.communication == "SEND"
                            for n in decision.proposal.needs
                            if n.need_ref == need.need_ref
                        ),
                    }
                )
            await cx.execute(
                "INSERT INTO pii.attention_private VALUES(%s,%s,%s)",
                (scope, decision.decision_ref, Jsonb(decision.model_dump(mode="json"))),
            )
            await cx.execute(
                "INSERT INTO pii.attention_decisions VALUES(%s,%s,%s,%s)",
                (scope, decision.decision_ref, digest, Jsonb(controls)),
            )
            for item in decision.proposal.candidates:
                if item.action == "SUPPRESS":
                    continue
                need, _ = context.candidates[item.candidate_ref]
                judgment = next(n for n in decision.proposal.needs if n.need_ref == need.need_ref)
                obligation, _ = effective_attention_policy(need, judgment)
                if (
                    obligation == "OPTIONAL"
                    and item.action in {"DEFER", "RESEARCH", "BLOCK"}
                    and any(
                        r.replacement_candidate_ref == item.candidate_ref
                        for r in decision.proposal.commitments
                    )
                ):
                    # Explicit continuation reuses the original commitment below.
                    # A fresh required occurrence always retains its own identity.
                    continue
                commitment = AttentionCommitment(
                    commitment_ref="atcmt_"
                    + fingerprint([decision.decision_ref, item.candidate_ref])[:32],
                    tracking_ref=need.tracking_ref,
                    canonical_ref=need.brief.intent.canonical_ref,
                    canonical_version=need.brief.intent.canonical_version,
                    edit_token=need.edit_token,
                    candidate_ref=item.candidate_ref,
                    decision_ref=decision.decision_ref,
                    version=1,
                    state="BLOCKED" if item.action == "BLOCK" else "OPEN",
                    reconsider_at=item.reconsider_at or decision.decided_at,
                    expires_at=context.expires_at,
                )
                await self._transition(cx, scope, commitment)
            for need in context.needs:
                judgment = next(n for n in decision.proposal.needs if n.need_ref == need.need_ref)
                if need.brief.outcome.findings or judgment.communication == "SILENT":
                    continue
                await self._transition(
                    cx,
                    scope,
                    AttentionCommitment(
                        commitment_ref="atcmt_"
                        + fingerprint([decision.decision_ref, need.need_ref])[:32],
                        tracking_ref=need.tracking_ref,
                        canonical_ref=need.brief.intent.canonical_ref,
                        canonical_version=need.brief.intent.canonical_version,
                        edit_token=need.edit_token,
                        candidate_ref=need.need_ref,
                        decision_ref=decision.decision_ref,
                        version=1,
                        state="OPEN" if judgment.communication == "SEND" else "BLOCKED",
                        reconsider_at=judgment.reconsider_at or decision.decided_at,
                        expires_at=context.expires_at,
                    ),
                )
            for resolution in decision.proposal.commitments:
                old = next(
                    c for c in context.commitments if c.commitment_ref == resolution.commitment_ref
                )
                updated = AttentionCommitment.model_validate(
                    {
                        **old.model_dump(),
                        "version": old.version + 1,
                        "decision_ref": decision.decision_ref,
                        "reconsider_at": resolution.reconsider_at,
                        "candidate_ref": resolution.replacement_candidate_ref or old.candidate_ref,
                        "expires_at": context.expires_at
                        if resolution.replacement_candidate_ref
                        else old.expires_at,
                    }
                )
                await self._transition(cx, scope, updated)
            await cx.execute(
                "UPDATE pii.attention_epochs SET epoch=epoch+1 WHERE owner_scope=%s", (scope,)
            )

    @staticmethod
    async def _transition(cx: Connection, scope: str, commitment: AttentionCommitment) -> None:
        await cx.execute(
            "INSERT INTO pii.attention_transitions VALUES(%s,%s,%s,%s)",
            (
                scope,
                commitment.commitment_ref,
                commitment.version,
                Jsonb(commitment.model_dump(mode="json")),
            ),
        )

    async def feedback(self, principal: Principal, feedback: AttentionFeedback) -> None:
        async with self.database.transaction() as cx:
            await self.capture_feedback(cx, principal, feedback)

    @staticmethod
    async def capture_feedback(
        cx: Connection, principal: Principal, feedback: AttentionFeedback
    ) -> None:
        """Existing capture, also usable inside an atomic explicit product admission."""
        # Capture is allowed in either state. Lock before owner/tracking locks;
        # the origin trigger records the capture-era version in this transaction.
        await PostgresCapabilities.in_transaction(cx, fence=True)
        feedback = AttentionFeedback.model_validate_json(feedback.model_dump_json())
        if contains_research_secret_or_payment_data(feedback.model_dump(mode="json")):
            raise ValueError("feedback technical privacy denied")
        scope, digest = (
            owner_scope(principal),
            fingerprint(feedback.model_dump(mode="json", exclude={"recorded_at"})),
        )
        # Serialize source capture with the established owner lifecycle lock.
        await cx.execute(
            "SELECT pg_advisory_xact_lock(hashtextextended(%s,0))",
            (scope + ":retention",),
        )
        brief = await (
            await cx.execute(
                "SELECT * FROM pii.final_briefs WHERE owner_scope=%s AND brief_ref=%s "
                "AND expires_at>clock_timestamp()",
                (scope, feedback.brief_ref),
            )
        ).fetchone()
        if not brief:
            raise ValueError("feedback publication unavailable")
        tracking = await (
            await cx.execute(
                "SELECT id FROM pii.tracking WHERE owner_scope=%s AND id=%s "
                "AND removed_at IS NULL FOR UPDATE",
                (scope, brief["tracking_ref"]),
            )
        ).fetchone()
        revoked = await (
            await cx.execute(
                "SELECT 1 FROM pii.final_brief_revocations WHERE owner_scope=%s AND brief_ref=%s",
                (scope, feedback.brief_ref),
            )
        ).fetchone()
        if tracking is None or revoked:
            raise ValueError("feedback publication unavailable")
        await _epoch(cx, scope)
        old = await (
            await cx.execute(
                "SELECT fingerprint FROM pii.attention_feedback "
                "WHERE owner_scope=%s AND feedback_ref=%s",
                (scope, feedback.feedback_ref),
            )
        ).fetchone()
        if old:
            if old["fingerprint"] != digest:
                raise ValueError("feedback idempotency conflict")
            return
        await cx.execute(
            "INSERT INTO pii.attention_feedback VALUES(%s,%s,%s,%s,%s,%s,%s)",
            (
                scope,
                feedback.feedback_ref,
                feedback.brief_ref,
                brief["run_ref"],
                digest,
                Jsonb(feedback.model_dump(mode="json")),
                brief["expires_at"],
            ),
        )
        await cx.execute(
            "UPDATE pii.attention_epochs SET epoch=epoch+1 WHERE owner_scope=%s", (scope,)
        )


async def validate_persisted_selection(
    cx: Connection, scope: str, run_ref: str, selection: BriefSelection
) -> None:
    await _lock_dependencies(cx, scope, selection.decision_ref)
    row = await (
        await cx.execute(
            "SELECT controls FROM pii.attention_decisions WHERE owner_scope=%s AND decision_ref=%s",
            (scope, selection.decision_ref),
        )
    ).fetchone()
    if not row or not any(
        c["run_ref"] == run_ref
        and c["selection_fingerprint"] == fingerprint(selection.model_dump(mode="json"))
        for c in row["controls"]
    ):
        raise ValueError("selection lacks exact committed attention authority")


async def attention_published(cx: Connection, scope: str, run_ref: str, brief_ref: str) -> None:
    """Run inside the existing final publication transaction, never on a decision."""
    await _epoch(cx, scope)
    publication = await (
        await cx.execute(
            "SELECT body->'content'->'findings' AS findings, body->'outcome' AS outcome "
            "FROM pii.final_briefs "
            "WHERE owner_scope=%s AND run_ref=%s AND brief_ref=%s",
            (scope, run_ref, brief_ref),
        )
    ).fetchone()
    if publication is None:
        raise ValueError("attention exposure requires an actual publication")
    published = {candidate_ref(run_ref, f["finding_ref"]) for f in publication["findings"]}
    rows = await (
        await cx.execute(
            "SELECT d.decision_ref,d.controls FROM pii.attention_decisions d "
            "JOIN pii.attention_dependencies x USING(owner_scope,decision_ref) "
            "WHERE d.owner_scope=%s AND x.run_ref=%s",
            (scope, run_ref),
        )
    ).fetchall()
    for row in rows:
        controls = next((c for c in row["controls"] if c["run_ref"] == run_ref), None)
        if controls is None or controls["outcome_fingerprint"] != fingerprint(
            publication["outcome"]
        ):
            continue
        sent = {
            c["candidate_ref"]
            for c in controls["selection"]
            if c["action"] == "SEND" and c["candidate_ref"] in published
        }
        if controls["communicate"]:
            sent.add(controls["need_ref"])
        latest = await (
            await cx.execute(
                "SELECT DISTINCT ON(commitment_ref) body FROM pii.attention_transitions "
                "WHERE owner_scope=%s ORDER BY commitment_ref,version DESC",
                (scope,),
            )
        ).fetchall()
        for record in latest:
            c = AttentionCommitment.model_validate(record["body"])
            if (
                c.decision_ref == row["decision_ref"]
                and c.candidate_ref in sent
                and c.state in {"OPEN", "BLOCKED"}
            ):
                changed = AttentionCommitment.model_validate(
                    {
                        **c.model_dump(),
                        "version": c.version + 1,
                        "state": "FULFILLED",
                        "resolution": "PUBLISHED",
                        "publication_ref": brief_ref,
                    }
                )
                await PostgresAttentionRepository._transition(cx, scope, changed)
    await cx.execute("UPDATE pii.attention_epochs SET epoch=epoch+1 WHERE owner_scope=%s", (scope,))
