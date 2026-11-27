"""Immutable final publication; historical reads never confer execution authority."""

from typing import Any

from psycopg.types.json import Jsonb

from pib.adapters.postgres.attention import attention_published, validate_persisted_selection
from pib.adapters.postgres.database import Database, owner_scope
from pib.adapters.postgres.research import Connection, locked_run, retained_run
from pib.application.research_capabilities import component_versions
from pib.core.brief_quotation import (
    QUOTATION_DELIVERY_CAPABILITY,
    QUOTATION_DELIVERY_VERSION,
    quotation_candidates,
)
from pib.core.canonicalization import CanonicalIntent
from pib.core.errors import ErrorCategory
from pib.core.final_brief import (
    INCREMENTAL_FIDELITY,
    INCREMENTAL_WRITING_PROMPT,
    INCREMENTAL_WRITING_VERSION,
    QUOTED_FIDELITY,
    QUOTED_RENDERING_SCHEMA,
    QUOTED_WRITING_PROMPT,
    READER_COMPOSITION_VERSIONS,
    SELECTED_WRITING_PROMPT,
    BriefComposition,
    composition_fingerprint,
    composition_input,
    presentation_binding,
    reader_version_for_prompt,
    selected_writing_profile,
    validate_composition,
)
from pib.core.research import SourceObservation
from pib.identity.models import Principal
from pib.memory.research_privacy import contains_research_secret_or_payment_data
from pib.memory.source_passages import (
    brief_narrative,
    contains_source_passage,
    restricted_passages,
    rights_feedback_privacy_text,
)
from pib.persistence.final_briefs import PublishedBrief, publication_source_catalog
from pib.persistence.research_execution import (
    ResearchCompletion,
    ResearchEvent,
    ResearchLaunch,
    SourcePermit,
    utc_now,
)
from pib.runtime.policy import fail, fingerprint


async def _publication_outcome(
    cx: Connection, scope: str, run_ref: str, *, brief_ref: str | None, reason: str
) -> None:
    """Commit the actual publication outcome in the final brief's transaction."""
    event = ResearchEvent(
        event_ref=run_ref + ":brief-publication",
        actor="publication",
        kind="brief.publication.completed",
        summary="Final brief durably published."
        if brief_ref
        else "Final brief withheld: " + reason,
        occurred_at=utc_now(),
        data={
            "disposition": "PUBLISHED" if brief_ref else "WITHHELD",
            "brief_ref": brief_ref,
            "reason": reason,
        },
    )
    body = event.model_dump(mode="json")
    count = await (
        await cx.execute(
            "SELECT count(*) AS n FROM pii.research_events WHERE owner_scope=%s AND run_ref=%s",
            (scope, run_ref),
        )
    ).fetchone()
    if count and count["n"] >= 300:
        raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "RESEARCH_TIMELINE_LIMIT")
    await cx.execute(
        "INSERT INTO pii.research_events(owner_scope,run_ref,event_ref,fingerprint,body) "
        "VALUES(%s,%s,%s,%s,%s)",
        (
            scope,
            run_ref,
            event.event_ref,
            fingerprint({k: v for k, v in body.items() if k != "occurred_at"}),
            Jsonb(body),
        ),
    )


async def store_final_brief(
    cx: Connection,
    scope: str,
    run_ref: str,
    intent: CanonicalIntent,
    completion: ResearchCompletion,
    sources: tuple[SourceObservation, ...],
    composition: BriefComposition,
) -> None:
    """Called in the research completion transaction, before publication markers."""
    row = await locked_run(cx, scope, run_ref)
    composition = BriefComposition.model_validate_json(composition.model_dump_json())
    reader_version = reader_version_for_prompt(composition.prompt_version)
    launch_row = await (
        await cx.execute(
            "SELECT body FROM pii.research_launches WHERE owner_scope=%s AND run_ref=%s",
            (scope, run_ref),
        )
    ).fetchone()
    admitted_versions = (
        component_versions(ResearchLaunch.model_validate(launch_row["body"]).start)
        if launch_row is not None
        else {}
    )
    admitted_reader = admitted_versions.get("brief-reader-composition")
    selected_profile = selected_writing_profile(
        composition.selection,
        qualified_rendering=admitted_versions.get("brief-qualified-rendering") == "v0.1"
        and admitted_versions.get("brief-rendering") == "v0.2",
        admitted=admitted_versions.get("brief-selected-writing"),
    )
    expected_selected = (
        INCREMENTAL_WRITING_PROMPT
        if selected_profile == "brief-selected-writing:" + INCREMENTAL_WRITING_VERSION
        else QUOTED_WRITING_PROMPT
        if selected_profile == "brief-selected-writing:v0.2"
        else SELECTED_WRITING_PROMPT
        if selected_profile is not None
        else None
    )
    actual_selected = (
        composition.prompt_version
        if composition.prompt_version
        in {SELECTED_WRITING_PROMPT, QUOTED_WRITING_PROMPT, INCREMENTAL_WRITING_PROMPT}
        else None
    )
    if actual_selected != expected_selected:
        raise fail(ErrorCategory.AUTHORIZATION_DENIED, "BRIEF_SELECTED_WRITING_NOT_ADMITTED")
    if selected_profile is not None and (
        composition.schema_version
        != (
            QUOTED_RENDERING_SCHEMA
            if expected_selected == QUOTED_WRITING_PROMPT
            else "brief-rendering-response-v0.1"
        )
        or composition.fidelity_version
        != (
            QUOTED_FIDELITY
            if expected_selected == QUOTED_WRITING_PROMPT
            else INCREMENTAL_FIDELITY
            if expected_selected == INCREMENTAL_WRITING_PROMPT
            else "brief-fidelity-v0.13"
        )
        or any(
            attempt.fidelity is not None
            and attempt.fidelity.version != composition.fidelity_version
            for attempt in composition.attempts
        )
    ):
        raise fail(ErrorCategory.AUTHORIZATION_DENIED, "BRIEF_SELECTED_WRITING_VERSION_MISMATCH")
    if (
        reader_version is not None
        or (composition.selection is None and admitted_reader in {"v0.2", "v0.3"})
    ) and admitted_reader != reader_version:
        raise fail(ErrorCategory.AUTHORIZATION_DENIED, "BRIEF_READER_NOT_ADMITTED")
    if reader_version is not None and (
        composition.selection is not None
        or composition.schema_version != "final-brief-content-v0.2"
        or composition.fidelity_version != READER_COMPOSITION_VERSIONS[reader_version][1]
        or any(
            attempt.fidelity is not None
            and attempt.fidelity.version != composition.fidelity_version
            for attempt in composition.attempts
        )
    ):
        raise fail(ErrorCategory.AUTHORIZATION_DENIED, "BRIEF_READER_VERSION_MISMATCH")
    if composition.presentation_binding_fingerprint is not None:
        # Serialize with consent/correction/deletion before retaining a composition.
        await cx.execute(
            "SELECT generation FROM pii.user_knowledge_generations WHERE owner_scope=%s FOR UPDATE",
            (scope,),
        )
        personal = await (
            await cx.execute(
                "SELECT context_fingerprint,"
                "pii.personal_research_live(owner_scope,run_ref) AS live "
                "FROM pii.personal_research_bindings WHERE owner_scope=%s AND run_ref=%s",
                (scope, run_ref),
            )
        ).fetchone()
        if (
            reader_version is None
            or composition.selection is not None
            or personal is None
            or not personal["live"]
            or presentation_binding(personal["context_fingerprint"])
            != composition.presentation_binding_fingerprint
        ):
            raise fail(ErrorCategory.CONCURRENCY_CONFLICT, "BRIEF_PRESENTATION_BINDING_STALE")
    metadata = None
    if (
        composition.selection is not None
        and composition.selection.version == "brief-selection-v0.4"
    ):
        rows = await (
            await cx.execute(
                "SELECT body FROM pii.research_source_permits WHERE owner_scope=%s AND run_ref=%s",
                (scope, run_ref),
            )
        ).fetchall()
        metadata = publication_source_catalog(
            sources, tuple(SourcePermit.model_validate(item["body"]) for item in rows)
        )
    input = composition_input(
        intent,
        completion,
        sources,
        publication_sources=metadata,
        include_delivery_instructions=expected_selected == QUOTED_WRITING_PROMPT,
        include_investigation_summary=expected_selected == INCREMENTAL_WRITING_PROMPT,
    )
    if composition.input_fingerprint != composition_fingerprint(
        input,
        composition.selection,
        presentation_binding_fingerprint=composition.presentation_binding_fingerprint,
    ):
        raise ValueError("composition has mismatched approved research")
    if composition.selection is not None:
        await validate_persisted_selection(cx, scope, run_ref, composition.selection)
    release_rows = await (
        await cx.execute(
            "SELECT body FROM pii.research_source_permits WHERE owner_scope=%s AND run_ref=%s",
            (scope, run_ref),
        )
    ).fetchall()
    release_permits = tuple(SourcePermit.model_validate(item["body"]) for item in release_rows)
    if composition.disposition == "PUBLISHED" and composition.attempts[-1].quotations:
        if composition.selection is None or expected_selected != QUOTED_WRITING_PROMPT:
            raise ValueError("quotation lacks an admitted selected-writing policy")
        permitted_quotes = quotation_candidates(
            input.outcome.findings,
            composition.selection,
            input.assessments,
            sources,
            display_refs=frozenset(p.observation_ref for p in release_permits if p.display_excerpt),
            exception_refs=frozenset(
                p.observation_ref
                for p in release_permits
                if p.snapshot is None and p.source_lineage and p.operation_permissions
            ),
            delivery_instructions=input.delivery_instructions
            if admitted_versions.get(QUOTATION_DELIVERY_CAPABILITY) == QUOTATION_DELIVERY_VERSION
            else None,
        )
        if any(quote not in permitted_quotes for quote in composition.attempts[-1].quotations):
            raise ValueError("quotation differs from its admitted inspected passage")
    passages = restricted_passages(sources, release_permits)
    privacy_body = composition.model_dump(mode="json")
    for index, attempt in enumerate(composition.attempts):
        if attempt.content is not None and attempt.withholding_reason is not None:
            privacy_body["attempts"][index]["withholding_reason"] = rights_feedback_privacy_text(
                attempt.content, passages, attempt.withholding_reason
            )
    if (
        composition.selection is not None
        and composition.selection.version == "brief-selection-v0.4"
    ):
        # Authority above binds the exact selection to the committed Attention
        # decision. Recompute its full digest from the accompanying typed meaning;
        # only this bound structural leaf is opaque in the scan, never its prose.
        meaning = composition.communication_meaning
        if meaning is None or composition.selection.meaning_fingerprint != fingerprint(
            meaning.model_dump(mode="json")
        ):
            raise ValueError("semantic composition lacks bound reviewed meaning")
        privacy_body["selection"]["meaning_fingerprint"] = "opaque-identity"
    if contains_research_secret_or_payment_data(privacy_body):
        raise fail(ErrorCategory.INVALID_OPERATION, "BRIEF_PRIVACY_DENIED")
    if (
        composition.disposition == "PUBLISHED"
        and composition.attempts[-1].content is not None
        and contains_source_passage(brief_narrative(composition.attempts[-1].content), passages)
    ):
        # Application veto, not an invented independent evaluator judgment.
        # Keep the exact attempted content and fidelity/cost records internally.
        composition = composition.model_copy(
            update={"disposition": "WITHHELD", "application_veto": "source-passage-release-v0.1"}
        )
    digest = fingerprint(composition.model_dump(mode="json"))
    prior = await (
        await cx.execute(
            "SELECT fingerprint FROM pii.brief_compositions WHERE owner_scope=%s AND run_ref=%s",
            (scope, run_ref),
        )
    ).fetchone()
    if prior:
        if prior["fingerprint"] != digest:
            raise fail(ErrorCategory.CONCURRENCY_CONFLICT, "BRIEF_COMPOSITION_CONFLICT")
        return
    content = (
        validate_composition(input, composition) if composition.disposition == "PUBLISHED" else None
    )
    await cx.execute(
        "INSERT INTO pii.brief_compositions VALUES(%s,%s,%s,%s)",
        (scope, run_ref, digest, Jsonb(composition.model_dump(mode="json"))),
    )
    if completion.proposal.world_knowledge is not None:
        world = await (
            await cx.execute(
                "SELECT status FROM pii.world_commits WHERE owner_scope=%s AND run_ref=%s",
                (scope, run_ref),
            )
        ).fetchone()
        # Retain the exact independently judged composition attempt, but never
        # promote it to a published communication after failed reconciliation.
        if world is None or world["status"] != "COMMITTED":
            await _publication_outcome(
                cx, scope, run_ref, brief_ref=None, reason="WORLD_COMMIT_UNCONFIRMED"
            )
            return
    if content is None:
        await _publication_outcome(
            cx,
            scope,
            run_ref,
            brief_ref=None,
            reason=composition.application_veto
            or composition.attempts[-1].withholding_reason
            or "COMPOSITION_WITHHELD",
        )
        return
    incremental = composition.selection.incremental if composition.selection is not None else None
    if incremental is not None:
        baseline = await (
            await cx.execute(
                "SELECT 1 FROM pii.final_briefs b "
                "WHERE b.owner_scope=%s AND b.brief_ref=%s AND b.tracking_ref=%s "
                "AND b.run_ref<>%s AND b.expires_at>clock_timestamp() "
                "AND b.body->'intent'=%s "
                "AND NOT EXISTS (SELECT 1 FROM pii.final_brief_revocations v "
                "WHERE v.owner_scope=b.owner_scope AND v.brief_ref=b.brief_ref)",
                (
                    scope,
                    incremental.baseline_brief_ref,
                    row["tracking_ref"],
                    run_ref,
                    Jsonb(input.intent.model_dump(mode="json")),
                ),
            )
        ).fetchone()
        if baseline is None:
            await _publication_outcome(
                cx, scope, run_ref, brief_ref=None, reason="BASELINE_UNAVAILABLE"
            )
            return
    permits_rows = await (
        await cx.execute(
            "SELECT body FROM pii.research_source_permits WHERE owner_scope=%s AND run_ref=%s",
            (scope, run_ref),
        )
    ).fetchall()
    permits = tuple(SourcePermit.model_validate(item["body"]) for item in permits_rows)
    if {item.observation_ref for item in permits} != {item.observation_ref for item in sources}:
        raise ValueError("brief sources lack exact permits")
    clock = await (await cx.execute("SELECT clock_timestamp() AS now")).fetchone()
    assert clock is not None
    deadline = (
        min(row["expires_at"], *(item.expires_at for item in permits))
        if permits
        else row["expires_at"]
    )
    launch = await (
        await cx.execute(
            "SELECT body->'program'->>'expires_at' AS deadline FROM pii.research_launches "
            "WHERE owner_scope=%s AND run_ref=%s",
            (scope, run_ref),
        )
    ).fetchone()
    if launch:
        from datetime import datetime

        deadline = min(deadline, datetime.fromisoformat(launch["deadline"]))
    world_table = await (
        await cx.execute("SELECT to_regclass('pii.world_dependencies') AS available")
    ).fetchone()
    if world_table and world_table["available"]:
        inherited = await (
            await cx.execute(
                "SELECT min(expires_at) AS deadline FROM pii.world_dependencies "
                "WHERE owner_scope=%s AND consumer_run_ref=%s",
                (scope, run_ref),
            )
        ).fetchone()
        if inherited and inherited["deadline"]:
            deadline = min(deadline, inherited["deadline"])
    if deadline <= clock["now"]:
        raise fail(ErrorCategory.AUTHORIZATION_DENIED, "BRIEF_RIGHTS_EXPIRED")
    # Keep source locators/digests and supporting passages in assessments, never
    # full acquired excerpts or irrelevant source pages in the history snapshot.
    needed_assessments = {
        ref for finding in input.outcome.findings for ref in finding.assessment_refs
    }
    assessments = tuple(
        item for item in input.assessments if item.assessment_ref in needed_assessments
    )
    needed_sources = {item.observation_ref for item in assessments}
    needed_sources.update(ref for item in assessments for ref in item.competing_observation_refs)
    if incremental is not None:
        needed_sources.update(incremental.observation_refs)
    known_sources = {source.observation_ref for source in sources}
    needed_sources.update(
        ref
        for attempt in composition.attempts
        if attempt.fidelity
        for objection in attempt.fidelity.objections
        for ref in objection.context_refs
        if ref in known_sources
    )
    snapshot = tuple(
        SourceObservation.model_validate(
            {
                **source.model_dump(),
                "excerpt": None,
            }
        )
        for source in sources
        if source.observation_ref in needed_sources
    )
    brief = PublishedBrief(
        brief_ref="brf_" + fingerprint([scope, run_ref])[:32],
        tracking_ref=row["tracking_ref"],
        run_ref=run_ref,
        intent=input.intent,
        outcome=input.outcome,
        research_review_ref=input.research_review_ref,
        research_review_fingerprint=input.research_review_fingerprint,
        research_eligibility=input.eligibility,
        composition=composition,
        content=content,
        observations=snapshot,
        assessments=assessments,
        permits=tuple(item for item in permits if item.observation_ref in needed_sources),
        published_at=clock["now"],
        observed_through=input.observed_through,
        expires_at=deadline,
    )
    body = brief.model_dump(mode="json")
    await cx.execute(
        "INSERT INTO pii.final_briefs VALUES(%s,%s,%s,%s,%s,%s,%s,%s)",
        (
            scope,
            run_ref,
            brief.brief_ref,
            brief.tracking_ref,
            fingerprint(body),
            Jsonb(body),
            brief.published_at,
            deadline,
        ),
    )

    await attention_published(cx, scope, run_ref, brief.brief_ref)
    await _publication_outcome(
        cx, scope, run_ref, brief_ref=brief.brief_ref, reason="ALL_PUBLICATION_GATES_PASSED"
    )


class PostgresFinalBriefs:
    def __init__(self, database: Database) -> None:
        self.database = database

    async def _read(
        self,
        principal: Principal,
        tracking_ref: str,
        brief_ref: str | None = None,
        before: str | None = None,
    ) -> tuple[PublishedBrief, ...]:
        scope = owner_scope(principal)
        async with self.database.transaction() as cx:
            # Serialize with edit/remove and purge; use wall clock after locking.
            tracking = await (
                await cx.execute(
                    "SELECT id FROM pii.tracking WHERE owner_scope=%s AND id=%s "
                    "AND removed_at IS NULL FOR UPDATE",
                    (scope, tracking_ref),
                )
            ).fetchone()
            if tracking is None:
                return ()
            world = await (
                await cx.execute("SELECT to_regclass('pii.world_commits') AS available")
            ).fetchone()
            world_fence = (
                "AND (b.body->'composition'->>'prompt_version'<>'brief-composition-v0.2' "
                "OR EXISTS(SELECT 1 FROM pii.world_commits w WHERE w.owner_scope=b.owner_scope "
                "AND w.run_ref=b.run_ref AND w.status='COMMITTED')) "
                if world and world["available"]
                else "AND b.body->'composition'->>'prompt_version'<>'brief-composition-v0.2' "
            )
            rows = await (
                await cx.execute(
                    "SELECT b.body FROM pii.final_briefs b WHERE b.owner_scope=%s "
                    "AND b.tracking_ref=%s AND b.expires_at>clock_timestamp() "
                    "AND NOT EXISTS(SELECT 1 FROM pii.final_brief_revocations v "
                    "WHERE v.owner_scope=b.owner_scope AND v.brief_ref=b.brief_ref) "
                    + world_fence
                    + "AND (%s::text IS NULL OR b.brief_ref=%s) "
                    "AND (%s::text IS NULL OR (b.published_at,b.brief_ref)< "
                    "(SELECT published_at,brief_ref FROM pii.final_briefs "
                    "WHERE owner_scope=%s AND tracking_ref=%s AND brief_ref=%s)) "
                    "ORDER BY b.published_at DESC,b.brief_ref DESC LIMIT 21",
                    (
                        scope,
                        tracking_ref,
                        brief_ref,
                        brief_ref,
                        before,
                        scope,
                        tracking_ref,
                        before,
                    ),
                )
            ).fetchall()
        return tuple(PublishedBrief.model_validate(item["body"]) for item in rows)

    async def list(
        self, principal: Principal, tracking_ref: str, *, before: str | None = None
    ) -> tuple[PublishedBrief, ...]:
        return await self._read(principal, tracking_ref, before=before)

    async def revoke(self, principal: Principal, brief_ref: str) -> None:
        async with self.database.transaction() as cx:
            await cx.execute(
                "SELECT t.id FROM pii.tracking t JOIN pii.final_briefs b "
                "ON b.owner_scope=t.owner_scope AND b.tracking_ref=t.id "
                "WHERE b.owner_scope=%s AND b.brief_ref=%s FOR UPDATE OF t",
                (owner_scope(principal), brief_ref),
            )
            await cx.execute(
                "INSERT INTO pii.final_brief_revocations(owner_scope,brief_ref) "
                "SELECT owner_scope,brief_ref FROM pii.final_briefs "
                "WHERE owner_scope=%s AND brief_ref=%s ON CONFLICT DO NOTHING",
                (owner_scope(principal), brief_ref),
            )
            # Definitive source-rights withdrawal also invokes the existing run
            # lifecycle. This fences execution and purges source-bearing receipts
            # and composition copies through the established controlled authority.
            await cx.execute(
                "UPDATE pii.research_runs r SET revoked_at=coalesce(r.revoked_at,now()) "
                "FROM pii.final_briefs b WHERE b.owner_scope=%s AND b.brief_ref=%s "
                "AND r.owner_scope=b.owner_scope AND r.run_ref=b.run_ref",
                (owner_scope(principal), brief_ref),
            )

    async def get(
        self, principal: Principal, tracking_ref: str, brief_ref: str
    ) -> PublishedBrief | None:
        rows = await self._read(principal, tracking_ref, brief_ref)
        return rows[0] if rows else None

    async def composition(self, principal: Principal, run_ref: str) -> dict[str, Any] | None:
        async with self.database.transaction() as cx:
            await retained_run(cx, owner_scope(principal), run_ref)
            row = await (
                await cx.execute(
                    "SELECT body FROM pii.brief_compositions WHERE owner_scope=%s AND run_ref=%s",
                    (owner_scope(principal), run_ref),
                )
            ).fetchone()
        return row["body"] if row else None
