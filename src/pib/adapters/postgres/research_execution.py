"""Owner/version-fenced commands, ordered events and aggregate research exposure."""

import hashlib
import json
from collections.abc import Awaitable, Callable
from math import isfinite
from typing import Any

from psycopg.types.json import Jsonb

from pib.adapters.postgres.attention import validate_persisted_selection
from pib.adapters.postgres.capabilities import PostgresCapabilities
from pib.adapters.postgres.database import Database, owner_scope
from pib.adapters.postgres.final_briefs import store_final_brief
from pib.adapters.postgres.research import (
    PostgresResearchRepository,
    locked_run,
    retained_run,
    storage_record,
)
from pib.adapters.postgres.research_content import SourceCheck, require_source_storage
from pib.adapters.postgres.world import commit_world
from pib.application.research_capabilities import component_versions
from pib.core.canonicalization import CanonicalIntent
from pib.core.errors import ErrorCategory
from pib.core.final_brief import BriefComposition
from pib.core.research import SourceObservation
from pib.core.research_review import validate_publication_review
from pib.identity.models import Principal
from pib.memory.research_privacy import contains_research_secret_or_payment_data
from pib.memory.source_passages import (
    contains_source_passage,
    research_narrative,
    restricted_passages,
)
from pib.memory.technical_privacy import contains_obvious_secret_or_payment_data
from pib.persistence.research import ResearchStorageRecord
from pib.persistence.research_execution import (
    ResearchCompletion,
    ResearchEvent,
    ResearchFinancialStatus,
    ResearchLaunch,
    ResearchProgram,
    ResearchTokenCapacity,
    SourcePermit,
    utc_now,
)
from pib.runtime.feasibility import RemainingSequence, check_sequence_scope
from pib.runtime.policy import fail, fingerprint
from pib.runtime.records import (
    AgentRunRecord,
    OperationKind,
    OperationStatus,
    RuntimeOperationRecord,
)
from pib.specialization import SkillCatalogSnapshot, SkillRef, validate_selection
from pib.specialization.consumption import SkillSelection
from pib.tools.research import InspectionResult


async def validate_evidence_isolation_review(
    cx: Any, scope: str, run_ref: str, assessment_ref: str, review_fingerprint: str | None
) -> None:
    """Bind isolation to the latest review and its immutable owner/run-scoped event."""
    any_event = await (
        await cx.execute(
            "SELECT 1 FROM pii.research_events WHERE owner_scope=%s "
            "AND run_ref=%s AND body->>'kind'='research.evidence-isolation' LIMIT 1",
            (scope, run_ref),
        )
    ).fetchone()
    if any_event:
        started = await (
            await cx.execute(
                "SELECT event_ref FROM pii.research_events WHERE owner_scope=%s "
                "AND run_ref=%s AND body->>'kind'='evaluation.started' "
                "ORDER BY sequence DESC LIMIT 1",
                (scope, run_ref),
            )
        ).fetchone()
        if (
            started is None
            or not started["event_ref"].endswith(":review-started")
            or assessment_ref != started["event_ref"].removesuffix("-started")
        ):
            raise fail(ErrorCategory.INVALID_OPERATION, "RESEARCH_ISOLATION_REVIEW_MISMATCH")
    event = await (
        await cx.execute(
            "SELECT body FROM pii.research_events WHERE owner_scope=%s "
            "AND run_ref=%s AND event_ref=%s",
            (scope, run_ref, assessment_ref + ":evidence-isolation"),
        )
    ).fetchone()
    data = event["body"].get("data", {}) if event else {}
    data = data if isinstance(data, dict) else {}
    expected = (
        data.get("fingerprint")
        if event
        and event["body"].get("kind") == "research.evidence-isolation"
        and data.get("version") == "v0.1"
        else None
    )
    if (event is not None and not isinstance(expected, str)) or review_fingerprint != expected:
        raise fail(ErrorCategory.INVALID_OPERATION, "RESEARCH_ISOLATION_REVIEW_MISMATCH")


def validate_platform_skill_receipt(
    operation: RuntimeOperationRecord, runtime_run_ref: str
) -> tuple[SkillCatalogSnapshot, tuple[SkillRef, ...]]:
    """Validate a trusted, owner-loaded selector receipt without promoting its output authority."""
    metadata = operation.attribution.get("specialization")
    if (
        operation.agent_run_id != runtime_run_ref
        or operation.kind != OperationKind.MODEL
        or operation.status != OperationStatus.SUCCEEDED
        or not isinstance(metadata, dict)
        or metadata.get("phase") != "selection"
        or not operation.result
        or "output" not in operation.result
    ):
        raise fail(ErrorCategory.INVALID_OPERATION, "RESEARCH_SKILL_SELECTION_RECEIPT_MISMATCH")
    snapshot = SkillCatalogSnapshot.model_validate(metadata.get("catalog"))
    selected = SkillSelection.model_validate(operation.result["output"])
    definitions = validate_selection(snapshot, selected.references)
    grants = metadata.get("granted_skill_ids")
    evaluator = metadata.get("evaluator")
    if (
        not isinstance(grants, list)
        or any(not isinstance(item, str) for item in grants)
        or not {item.skill_id for item in snapshot.definitions}.issubset(grants)
        or not isinstance(evaluator, bool)
        or evaluator != snapshot.task_scope.endswith("-evaluation")
        or any(
            item.instruction_purpose not in {None, "evaluator" if evaluator else "actor"}
            for item in definitions
        )
    ):
        raise fail(ErrorCategory.INVALID_OPERATION, "RESEARCH_SKILL_SELECTION_GRANT_MISMATCH")
    return snapshot, selected.references


def validate_generic_research_skill_context(
    pinned: SkillCatalogSnapshot | None,
    refs: tuple[SkillRef, ...],
    catalog_fingerprint: object,
    empty_catalog: SkillCatalogSnapshot | None = None,
) -> None:
    """An immutable application receipt can attest to a now-empty admitted subset."""
    if pinned is None:
        valid = catalog_fingerprint is None and empty_catalog is None
    elif empty_catalog is not None:
        valid = (
            not empty_catalog.definitions
            and not empty_catalog.approvals
            and empty_catalog.catalog_version == pinned.catalog_version
            and empty_catalog.responsibility == pinned.responsibility
            and empty_catalog.task_scope == pinned.task_scope
            and catalog_fingerprint == fingerprint(empty_catalog.model_dump(mode="json"))
        )
    else:
        valid = not pinned.definitions and catalog_fingerprint == fingerprint(
            pinned.model_dump(mode="json")
        )
    if refs or not valid:
        raise fail(ErrorCategory.INVALID_OPERATION, "RESEARCH_SKILL_SELECTION_RECEIPT_MISMATCH")


class PostgresResearchSessions:
    source_storage_check: SourceCheck | None = None

    async def world_commit_status(self, principal: Principal, run_ref: str) -> str | None:
        async with self.database.transaction() as cx:
            await retained_run(cx, owner_scope(principal), run_ref)
            row = await (
                await cx.execute(
                    "SELECT status FROM pii.world_commits WHERE owner_scope=%s AND run_ref=%s",
                    (owner_scope(principal), run_ref),
                )
            ).fetchone()
        return str(row["status"]) if row else None

    async def history_candidates(
        self, principal: Principal, identity: str, excluding: str
    ) -> tuple[str, ...]:
        async with self.database.transaction() as cx:
            rows = await (
                await cx.execute(
                    "SELECT r.run_ref FROM pii.research_runs r "
                    "JOIN pii.research_completions c USING(owner_scope,run_ref) "
                    "WHERE r.owner_scope=%s AND r.tracking_ref=%s AND r.run_ref<>%s "
                    "AND r.admission->>'focused_scope_ref' IS NULL "
                    "AND r.expires_at>clock_timestamp() "
                    "ORDER BY r.created_at DESC LIMIT 3",
                    (owner_scope(principal), identity, excluding),
                )
            ).fetchall()
        return tuple(row["run_ref"] for row in rows)

    def __init__(
        self, database: Database, *, token_capacity: ResearchTokenCapacity | None = None
    ) -> None:
        self.database = database
        self.token_capacity = token_capacity
        self.artifacts = PostgresResearchRepository(database)
        self.private_context_check: Callable[[Principal, str], Awaitable[None]] | None = None

    async def runtime_record(self, principal: Principal, run_ref: str) -> AgentRunRecord | None:
        await self._private_access(principal, run_ref)
        async with self.database.transaction() as cx:
            row = await (
                await cx.execute(
                    "SELECT x.record FROM pii.runs x JOIN pii.research_runs r "
                    "ON r.runtime_run_ref=x.run_id AND r.owner_scope=x.owner_scope "
                    "WHERE r.owner_scope=%s AND r.run_ref=%s",
                    (owner_scope(principal), run_ref),
                )
            ).fetchone()
        await self._private_access(principal, run_ref)
        return AgentRunRecord.model_validate(row["record"]) if row else None

    async def _private_access(self, principal: Principal, run_ref: str) -> None:
        async with self.database.transaction() as cx:
            row = await (
                await cx.execute(
                    "SELECT pii.personal_research_live(%s,%s) AS live, "
                    "EXISTS(SELECT 1 FROM pii.personal_research_bindings "
                    "WHERE owner_scope=%s AND run_ref=%s) AS personal",
                    (owner_scope(principal), run_ref, owner_scope(principal), run_ref),
                )
            ).fetchone()
        if not row or not row["live"]:
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "PERSONAL_RESEARCH_PRIVATE_UNAVAILABLE")
        if row["personal"]:
            if self.private_context_check is None:
                raise fail(
                    ErrorCategory.AUTHORIZATION_DENIED, "PERSONAL_RESEARCH_ACCESS_UNAVAILABLE"
                )
            await self.private_context_check(principal, run_ref)

    async def permits(self, principal: Principal, run_ref: str) -> tuple[SourcePermit, ...]:
        async with self.database.transaction() as cx:
            await retained_run(cx, owner_scope(principal), run_ref)
            rows = await (
                await cx.execute(
                    "SELECT body FROM pii.research_source_permits "
                    "WHERE owner_scope=%s AND run_ref=%s "
                    "ORDER BY observation_ref LIMIT 40",
                    (owner_scope(principal), run_ref),
                )
            ).fetchall()
        return tuple(SourcePermit.model_validate(row["body"]) for row in rows)

    async def inspection_metadata(
        self, principal: Principal, run_ref: str
    ) -> dict[str, InspectionResult]:
        """Owner-scoped existing receipts, admitted at the same retained-content fence."""
        async with self.database.transaction() as cx:
            rows = await (
                await cx.execute(
                    "SELECT o.operation_ref,o.record->'result'->'content' AS content "
                    "FROM pii.operations o JOIN pii.research_runs r ON r.runtime_run_ref=o.run_id "
                    "WHERE r.owner_scope=%s AND r.run_ref=%s "
                    "AND o.record->>'kind'='TOOL' AND o.record->>'status'='SUCCEEDED' "
                    "AND o.record->'attribution'->>'tool'='research.inspect' "
                    "AND o.record->'result'->'content'->>'metadata_version'='v0.1' "
                    "ORDER BY o.operation_ref LIMIT 40",
                    (owner_scope(principal), run_ref),
                )
            ).fetchall()
            if rows:
                await require_source_storage(
                    cx,
                    principal,
                    run_ref=run_ref,
                    source_check=self.source_storage_check,
                    metadata_only=True,
                )
            # Preserve the established source-fence-before-run-lock ordering.
            await retained_run(cx, owner_scope(principal), run_ref)
        return {
            row["operation_ref"]: InspectionResult.model_validate(row["content"]) for row in rows
        }

    async def financial_status(self, principal: Principal, run_ref: str) -> ResearchFinancialStatus:
        """Prove settled operation identities without reading model/source content."""
        async with self.database.transaction() as cx:
            parent = await (
                await cx.execute(
                    "SELECT r.runtime_run_ref,l.program_ref FROM pii.research_runs r "
                    "JOIN pii.research_launches l USING(owner_scope,run_ref) "
                    "JOIN pii.tracking t ON t.owner_scope=r.owner_scope AND t.id=r.tracking_ref "
                    "WHERE r.owner_scope=%s AND r.run_ref=%s AND t.removed_at IS NULL",
                    (owner_scope(principal), run_ref),
                )
            ).fetchone()
            if parent is None:
                raise fail(ErrorCategory.AUTHORIZATION_DENIED, "RESEARCH_FINANCE_UNAVAILABLE")
            receipts = await (
                await cx.execute(
                    "SELECT operation_ref,fingerprint,record->>'status' AS status,"
                    "CASE WHEN jsonb_typeof(record->'usage'->'cost_usd')='number' "
                    "THEN (record->'usage'->>'cost_usd')::numeric END AS cost, "
                    # Match settle's psycopg float8 -> numeric parameter conversion.
                    # Keep raw receipt cost separately to detect every tariff breach.
                    "CASE WHEN jsonb_typeof(record->'usage'->'cost_usd')='number' "
                    "THEN (record->'usage'->>'cost_usd')::double precision::numeric "
                    "END AS settlement_cost "
                    "FROM pii.operations WHERE run_id=%s "
                    "AND record->>'kind' IN ('MODEL','TOOL')",
                    (parent["runtime_run_ref"],),
                )
            ).fetchall()
            reservations = await (
                await cx.execute(
                    "SELECT program_ref,operation_ref,fingerprint,reserved_usd,actual_usd "
                    "FROM pii.research_budget_operations WHERE owner_scope=%s AND run_ref=%s",
                    (owner_scope(principal), run_ref),
                )
            ).fetchall()
        by_ref = {row["operation_ref"]: row for row in receipts}
        settled = bool(receipts) and len(receipts) == len(reservations)
        actual, unresolved = 0.0, 0.0
        unsettled_count, unresolved_count = 0, 0
        for reservation in reservations:
            receipt = by_ref.get(reservation["operation_ref"])
            matched = (
                receipt is not None
                and receipt["fingerprint"] == reservation["fingerprint"]
                and reservation["program_ref"] == parent["program_ref"]
            )
            known = (
                receipt["cost"]
                if matched and receipt is not None and receipt["status"] in {"SUCCEEDED", "FAILED"}
                else None
            )
            paid = reservation["actual_usd"]
            if paid is None:
                unsettled_count += 1
                settled = False
            if paid is not None:
                actual += float(paid)
            else:
                unresolved += float(reservation["reserved_usd"])
                unresolved_count += 1
            if (
                not matched
                or receipt is None
                or receipt["status"] != "SUCCEEDED"
                or known is None
                or paid != receipt["settlement_cost"]
                or known > reservation["reserved_usd"]
                or (paid is not None and paid > reservation["reserved_usd"])
            ):
                settled = False
        return ResearchFinancialStatus(
            operation_count=len(receipts),
            unsettled_operation_count=unsettled_count,
            unresolved_operation_count=unresolved_count,
            actual_cost_usd=actual,
            unresolved_cost_usd=unresolved,
            all_operations_succeeded=bool(receipts)
            and all(row["status"] == "SUCCEEDED" for row in receipts),
            exact_settlement_complete=settled,
        )

    async def remaining_budget(self, principal: Principal, launch: ResearchLaunch) -> float:
        """Conservative read-only projection; reserve remains the financial authority."""
        await self.live_record(principal, launch.admission.run_ref)
        async with self.database.transaction() as cx:
            row = await (
                await cx.execute(
                    "SELECT coalesce(sum(coalesce(actual_usd,reserved_usd)),0) AS exposure "
                    "FROM pii.research_budget_operations WHERE program_ref=%s",
                    (launch.program.program_ref,),
                )
            ).fetchone()
        assert row is not None
        # Conservatively retain the UAT reserve; never release it in a sizing check.
        return max(
            0.0,
            launch.program.approved_budget_usd
            - launch.program.uat_reserve_usd
            - float(row["exposure"]),
        )

    async def program_ready(self, program: ResearchProgram) -> bool:
        if program.expires_at <= utc_now():
            return False
        async with self.database.transaction() as cx:
            row = await (
                await cx.execute(
                    "SELECT fingerprint FROM pii.research_programs WHERE program_ref=%s",
                    (program.program_ref,),
                )
            ).fetchone()
        return row is not None and row["fingerprint"] == fingerprint(
            program.model_dump(mode="json")
        )

    async def admit(self, principal: Principal, launch: ResearchLaunch) -> ResearchLaunch:
        # This authority comes from trusted composition, never the request body.
        try:
            launch = ResearchLaunch.model_validate_json(launch.model_dump_json())
        except ValueError:
            raise fail(
                ErrorCategory.AUTHORIZATION_DENIED, "RESEARCH_TOKEN_CAPACITY_MISMATCH"
            ) from None
        if launch.token_capacity is not None:
            if launch.token_capacity != self.token_capacity:
                raise fail(
                    ErrorCategory.AUTHORIZATION_DENIED, "RESEARCH_TOKEN_CAPACITY_NOT_APPROVED"
                )
        elif launch.start.limits != launch.program.limits:
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "RESEARCH_LIMITS_NOT_APPROVED")
        if launch.token_capacity is not None and launch.token_capacity.expires_at <= utc_now():
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "RESEARCH_TOKEN_CAPACITY_EXPIRED")
        if not await self.program_ready(launch.program):
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "RESEARCH_PROGRAM_NOT_APPROVED")
        if launch.start.principal != principal:
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "RESEARCH_OWNER_MISMATCH")
        focused = launch.focused_scope
        if (focused is None) != (launch.admission.focused_scope_ref is None) or (
            focused is not None
            and (
                focused.child_ref != launch.admission.run_ref
                or focused.evaluator_fingerprint != launch.admission.focused_scope_fingerprint
                or focused.fence.parent_intent != launch.admission.intent
            )
        ):
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "FOCUSED_SCOPE_MISMATCH")
        if launch.admission.source_binding is None:
            await self.artifacts.admit(principal, launch.admission)
        body = launch.model_dump(mode="json")
        digest, scope = fingerprint(body), owner_scope(principal)
        async with self.database.transaction() as cx:
            if launch.admission.source_binding is not None:
                # Demo command and immutable launch commit atomically under the item lock.
                admitted = await self.artifacts.admit_in_transaction(
                    cx, principal, launch.admission
                )
                if admitted.admission != launch.admission:
                    original_binding = admitted.admission.source_binding
                    assert original_binding is not None
                    body["admission"] = admitted.admission.model_dump(mode="json")
                    body["start"]["input"]["source_binding"] = original_binding.model_dump(
                        mode="json"
                    )
                    launch = ResearchLaunch.model_validate(body)
                    digest = fingerprint(body)
            if launch.start.input.get("execution_key"):
                if not (
                    await PostgresCapabilities.in_transaction(cx, fence=True)
                ).enable_recurring_monitoring:
                    raise fail(ErrorCategory.AUTHORIZATION_DENIED, "RECURRING_MONITORING_DISABLED")
            await locked_run(cx, scope, launch.admission.run_ref)
            prior = await (
                await cx.execute(
                    "SELECT fingerprint,body FROM pii.research_launches "
                    "WHERE owner_scope=%s AND run_ref=%s",
                    (scope, launch.admission.run_ref),
                )
            ).fetchone()
            if prior:
                if prior["fingerprint"] != digest:
                    # The first admission pins availability. Concurrent/retried
                    # identical commands may observe a newer settings version,
                    # but must recover that original pin rather than rebind it.
                    commands = []
                    for value in (prior["body"], body):
                        start = value["start"]
                        command_input = {
                            key: item
                            for key, item in start["input"].items()
                            if key != "admin_capabilities"
                        }
                        commands.append({**value, "start": {**start, "input": command_input}})
                    if commands[0] != commands[1]:
                        raise fail(ErrorCategory.CONCURRENCY_CONFLICT, "RESEARCH_LAUNCH_CONFLICT")
                return ResearchLaunch.model_validate(prior["body"])
            await cx.execute(
                "INSERT INTO pii.research_launches VALUES(%s,%s,%s,%s,%s)",
                (scope, launch.admission.run_ref, launch.program.program_ref, digest, Jsonb(body)),
            )
        return launch

    async def launch(self, principal: Principal, run_ref: str) -> ResearchLaunch | None:
        async with self.database.transaction() as cx:
            row = await (
                await cx.execute(
                    "SELECT l.body FROM pii.research_launches l JOIN pii.research_runs r "
                    "USING(owner_scope,run_ref) JOIN pii.tracking t "
                    "ON t.owner_scope=r.owner_scope AND t.id=r.tracking_ref "
                    "WHERE l.owner_scope=%s AND l.run_ref=%s AND t.removed_at IS NULL",
                    (owner_scope(principal), run_ref),
                )
            ).fetchone()
            if row and row["body"].get("focused_scope") is not None:
                await retained_run(cx, owner_scope(principal), run_ref)
            return ResearchLaunch.model_validate(row["body"]) if row else None

    async def latest(
        self, principal: Principal, tracking_id: str, *, on_demand_only: bool = False
    ) -> ResearchLaunch | None:
        async with self.database.transaction() as cx:
            row = await (
                await cx.execute(
                    "SELECT l.body FROM pii.research_launches l JOIN pii.research_runs r "
                    "USING(owner_scope,run_ref) JOIN pii.tracking t "
                    "ON t.owner_scope=r.owner_scope AND t.id=r.tracking_ref "
                    "WHERE l.owner_scope=%s AND r.tracking_ref=%s AND t.removed_at IS NULL "
                    "AND t.record->>'canonical_ref'=r.canonical_ref "
                    "AND (t.record->>'canonical_version')::int=r.canonical_version "
                    "AND t.record->>'edit_token'=r.edit_token "
                    "AND r.admission->>'focused_scope_ref' IS NULL "
                    "AND COALESCE(l.body->'start'->'input'->>'purpose','research')<>'fulfilment' "
                    "AND (NOT %s OR l.body->'start'->'input'->>'execution_key' IS NULL) "
                    "ORDER BY r.created_at DESC LIMIT 1",
                    (owner_scope(principal), tracking_id, on_demand_only),
                )
            ).fetchone()
        return ResearchLaunch.model_validate(row["body"]) if row else None

    async def live_record(self, principal: Principal, run_ref: str) -> ResearchStorageRecord:
        return await self._record(principal, run_ref, execution=True)

    async def retained_record(self, principal: Principal, run_ref: str) -> ResearchStorageRecord:
        return await self._record(principal, run_ref, execution=False)

    async def _record(
        self, principal: Principal, run_ref: str, *, execution: bool
    ) -> ResearchStorageRecord:
        async with self.database.transaction() as cx:
            scope = owner_scope(principal)
            row = await (locked_run if execution else retained_run)(cx, scope, run_ref)
            expired = await (
                await cx.execute(
                    "SELECT 1 FROM pii.research_source_permits WHERE owner_scope=%s AND run_ref=%s "
                    "AND (body->>'expires_at')::timestamptz<=clock_timestamp() LIMIT 1",
                    (scope, run_ref),
                )
            ).fetchone()
            if expired:
                raise fail(ErrorCategory.AUTHORIZATION_DENIED, "SOURCE_RIGHTS_EXPIRED")
            return storage_record(row)

    async def event(
        self, principal: Principal, run_ref: str, event: ResearchEvent
    ) -> ResearchEvent:
        if contains_research_secret_or_payment_data(event.model_dump(mode="json")):
            raise fail(ErrorCategory.INVALID_OPERATION, "RESEARCH_EVENT_PRIVACY_DENIED")
        body = event.model_dump(mode="json")
        digest = fingerprint({k: v for k, v in body.items() if k != "occurred_at"})
        scope = owner_scope(principal)
        async with self.database.transaction() as cx:
            if event.kind != "operation.completed":
                await require_source_storage(
                    cx, principal, run_ref=run_ref, source_check=self.source_storage_check
                )
            await locked_run(cx, scope, run_ref)
            prior = await (
                await cx.execute(
                    "SELECT fingerprint,body FROM pii.research_events "
                    "WHERE owner_scope=%s AND run_ref=%s AND event_ref=%s",
                    (scope, run_ref, event.event_ref),
                )
            ).fetchone()
            if prior:
                if prior["fingerprint"] != digest:
                    raise fail(ErrorCategory.CONCURRENCY_CONFLICT, "RESEARCH_EVENT_CONFLICT")
                return ResearchEvent.model_validate(prior["body"])
            count = await (
                await cx.execute(
                    "SELECT count(*) AS n FROM pii.research_events "
                    "WHERE owner_scope=%s AND run_ref=%s",
                    (scope, run_ref),
                )
            ).fetchone()
            if count and count["n"] >= 300:
                raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "RESEARCH_TIMELINE_LIMIT")
            await cx.execute(
                "INSERT INTO pii.research_events(owner_scope,run_ref,event_ref,fingerprint,body) "
                "VALUES(%s,%s,%s,%s,%s)",
                (scope, run_ref, event.event_ref, digest, Jsonb(body)),
            )
        return event

    async def observations(
        self, principal: Principal, run_ref: str
    ) -> tuple[SourceObservation, ...]:
        async with self.database.transaction() as cx:
            await retained_run(cx, owner_scope(principal), run_ref)
            rows = await (
                await cx.execute(
                    "SELECT o.body FROM pii.research_observations o "
                    "JOIN pii.research_source_permits p USING(owner_scope,run_ref,observation_ref) "
                    "WHERE o.owner_scope=%s AND o.run_ref=%s "
                    "AND (p.body->>'expires_at')::timestamptz>clock_timestamp() "
                    "ORDER BY o.observation_ref LIMIT 40",
                    (owner_scope(principal), run_ref),
                )
            ).fetchall()
        return tuple(SourceObservation.model_validate(row["body"]) for row in rows)

    async def store_source(
        self,
        principal: Principal,
        run_ref: str,
        observation: SourceObservation,
        permit: SourcePermit,
    ) -> None:
        if (
            permit.observation_ref != observation.observation_ref
            or permit.snapshot != observation.snapshot
            or permit.expires_at <= utc_now()
            or permit.pdf != observation.pdf
        ):
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "SOURCE_PERMIT_INVALID")
        if observation.pdf is not None:
            observation = SourceObservation.model_validate_json(observation.model_dump_json())
        if (
            not permit.source_lineage
            or len(permit.source_lineage) != len(permit.lineage_rights_refs)
            or permit.source_lineage[-1] != str(observation.source_url)
            or permit.lineage_rights_refs[-1] != permit.rights_ref
            or observation.source_origin_ref != permit.rights_ref
        ):
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "SOURCE_PERMIT_LINEAGE_INVALID")
        if observation.excerpt and contains_obvious_secret_or_payment_data(observation.excerpt):
            raise fail(ErrorCategory.INVALID_OPERATION, "SOURCE_TECHNICAL_PRIVACY_DENIED")
        async with self.database.transaction() as cx:
            await require_source_storage(
                cx,
                principal,
                run_ref=run_ref,
                incoming=(permit,),
                source_check=self.source_storage_check,
            )
            scope = owner_scope(principal)
            storage = await locked_run(cx, scope, run_ref)
            if permit.expires_at <= utc_now():
                raise fail(ErrorCategory.AUTHORIZATION_DENIED, "SOURCE_PERMIT_EXPIRED")
            if permit.expires_at > storage["expires_at"]:
                raise fail(ErrorCategory.AUTHORIZATION_DENIED, "SOURCE_RETENTION_EXCEEDS_RUN")
            observed = observation.model_dump(mode="json")
            prior_observation = await (
                await cx.execute(
                    "SELECT fingerprint FROM pii.research_observations "
                    "WHERE owner_scope=%s AND run_ref=%s AND observation_ref=%s",
                    (scope, run_ref, observation.observation_ref),
                )
            ).fetchone()
            if prior_observation and prior_observation["fingerprint"] != fingerprint(observed):
                raise fail(ErrorCategory.CONCURRENCY_CONFLICT, "SOURCE_OBSERVATION_CONFLICT")
            if not prior_observation:
                await cx.execute(
                    "INSERT INTO pii.research_observations VALUES(%s,%s,%s,%s,%s)",
                    (
                        scope,
                        run_ref,
                        observation.observation_ref,
                        fingerprint(observed),
                        Jsonb(observed),
                    ),
                )
            prior = await (
                await cx.execute(
                    "SELECT body FROM pii.research_source_permits "
                    "WHERE owner_scope=%s AND run_ref=%s AND observation_ref=%s",
                    (scope, run_ref, permit.observation_ref),
                )
            ).fetchone()
            body = permit.model_dump(mode="json")
            if prior:
                if prior["body"] != body:
                    raise fail(ErrorCategory.CONCURRENCY_CONFLICT, "SOURCE_PERMIT_CONFLICT")
                return
            await cx.execute(
                "INSERT INTO pii.research_source_permits VALUES(%s,%s,%s,%s)",
                (scope, run_ref, permit.observation_ref, Jsonb(body)),
            )

    async def completion(self, principal: Principal, run_ref: str) -> ResearchCompletion | None:
        await self._private_access(principal, run_ref)
        async with self.database.transaction() as cx:
            await retained_run(cx, owner_scope(principal), run_ref)
            row = await (
                await cx.execute(
                    "SELECT body FROM pii.research_completions WHERE owner_scope=%s AND run_ref=%s",
                    (owner_scope(principal), run_ref),
                )
            ).fetchone()
        await self._private_access(principal, run_ref)
        return ResearchCompletion.model_validate(row["body"]) if row else None

    async def finish(
        self,
        principal: Principal,
        run_ref: str,
        intent: CanonicalIntent,
        completion: ResearchCompletion,
        composition: BriefComposition | None = None,
    ) -> None:
        launch = await self.launch(principal, run_ref)
        focused = launch.focused_scope if launch else None
        if focused is not None and composition is not None:
            raise fail(ErrorCategory.INVALID_OPERATION, "CHILD_PARENT_EFFECT_DENIED")
        sources = await self.observations(principal, run_ref)
        disposition = validate_publication_review(
            intent, completion.proposal, sources, completion.review, focused_scope=focused
        )
        if disposition != completion.disposition:
            raise fail(ErrorCategory.INVALID_OPERATION, "RESEARCH_PUBLICATION_DISPOSITION")
        if contains_research_secret_or_payment_data(completion.model_dump(mode="json")):
            raise fail(ErrorCategory.INVALID_OPERATION, "RESEARCH_COMPLETION_PRIVACY_DENIED")
        body, scope = completion.model_dump(mode="json"), owner_scope(principal)
        digest = fingerprint(body)
        async with self.database.transaction() as cx:
            await require_source_storage(
                cx, principal, run_ref=run_ref, source_check=self.source_storage_check
            )
            if composition is not None:
                settings = await PostgresCapabilities.in_transaction(cx, fence=True)
                admitted = launch.start.input.get("admin_capabilities", {}) if launch else {}
                if not settings.enable_brief_composition or not (
                    isinstance(admitted, dict) and admitted.get("enable_brief_composition") is True
                ):
                    # Costs/Runtime receipts survive; the evaluated research can still finish.
                    composition = None
            if composition is not None and composition.selection is not None:
                await validate_persisted_selection(cx, scope, run_ref, composition.selection)
            if completion.proposal.world_knowledge:
                await cx.execute(
                    "SELECT pg_advisory_xact_lock(hashtextextended(%s,0))", (scope + ":world",)
                )
            row = await locked_run(cx, scope, run_ref)
            any_quote_event = await (
                await cx.execute(
                    "SELECT 1 FROM pii.research_events WHERE owner_scope=%s "
                    "AND run_ref=%s AND body->>'kind'='research.quote-reconciliation' LIMIT 1",
                    (scope, run_ref),
                )
            ).fetchone()
            if any_quote_event:
                started = await (
                    await cx.execute(
                        "SELECT event_ref FROM pii.research_events WHERE owner_scope=%s "
                        "AND run_ref=%s AND body->>'kind'='evaluation.started' "
                        "ORDER BY sequence DESC LIMIT 1",
                        (scope, run_ref),
                    )
                ).fetchone()
                if (
                    started is None
                    or not started["event_ref"].endswith(":review-started")
                    or completion.review.assessment_ref
                    != started["event_ref"].removesuffix("-started")
                ):
                    raise fail(ErrorCategory.INVALID_OPERATION, "RESEARCH_QUOTE_REVIEW_MISMATCH")
            quote_event = await (
                await cx.execute(
                    "SELECT body FROM pii.research_events WHERE owner_scope=%s "
                    "AND run_ref=%s AND event_ref=%s",
                    (scope, run_ref, completion.review.assessment_ref + ":quote-reconciliation"),
                )
            ).fetchone()
            quote_data = quote_event["body"].get("data", {}) if quote_event else {}
            expected_quote_fingerprint = (
                quote_data.get("fingerprint") if quote_data.get("version") == "v0.1" else None
            )
            if (
                quote_event is not None and expected_quote_fingerprint is None
            ) or completion.review.quote_reconciliation_fingerprint != expected_quote_fingerprint:
                raise fail(ErrorCategory.INVALID_OPERATION, "RESEARCH_QUOTE_REVIEW_MISMATCH")
            await validate_evidence_isolation_review(
                cx,
                scope,
                run_ref,
                completion.review.assessment_ref,
                completion.review.evidence_isolation_fingerprint,
            )
            runtime = await (
                await cx.execute(
                    "SELECT record FROM pii.runs WHERE run_id=%s AND owner_scope=%s",
                    (row["runtime_run_ref"], scope),
                )
            ).fetchone()
            expected_history = (
                runtime["record"].get("working_state", {}).get("historical_fingerprint")
                if runtime
                else None
            )
            working = runtime["record"].get("working_state", {}) if runtime else {}
            capabilities = (
                runtime["record"]
                .get("snapshot", {})
                .get("versions", {})
                .get("capability_versions", {})
                if runtime
                else {}
            )
            if launch is not None:
                capabilities = component_versions(launch.start)
            platform_specialization = bool(capabilities.get("specialization-policy"))
            if platform_specialization and launch is None:
                raise fail(
                    ErrorCategory.INVALID_OPERATION, "RESEARCH_SKILL_REVIEW_CONTEXT_MISMATCH"
                )
            expected_investigation = None
            if launch and (launch.program.specialization_skill_ids or platform_specialization):
                receipt = await (
                    await cx.execute(
                        "SELECT body FROM pii.research_events WHERE owner_scope=%s "
                        "AND run_ref=%s AND event_ref=%s",
                        (scope, run_ref, completion.review.assessment_ref + ":context"),
                    )
                ).fetchone()
                latest_decision = await (
                    await cx.execute(
                        "SELECT event_ref,body FROM pii.research_events WHERE owner_scope=%s "
                        "AND run_ref=%s AND body->>'kind'='research.decision' "
                        "ORDER BY sequence DESC LIMIT 1",
                        (scope, run_ref),
                    )
                ).fetchone()
                data = receipt["body"].get("data", {}) if receipt else {}
                pinned_body = working.get("specialization_catalog")
                if (
                    not receipt
                    or not latest_decision
                    or latest_decision["event_ref"]
                    != (completion.review.assessment_ref.removesuffix(":review") + ":decision")
                    or data.get("selected")
                    != latest_decision["body"].get("data", {}).get("specializations")
                    or not data.get("investigation_fingerprint")
                ):
                    raise fail(
                        ErrorCategory.INVALID_OPERATION, "RESEARCH_SKILL_REVIEW_CONTEXT_MISMATCH"
                    )
                refs = tuple(SkillRef.model_validate(ref) for ref in data["selected"])
                retained_refs = tuple(
                    SkillRef.model_validate(ref)
                    for ref in working.get("selected_specializations", [])
                )
                if not set(retained_refs).issubset(refs):
                    raise fail(
                        ErrorCategory.INVALID_OPERATION, "RESEARCH_SKILL_REVIEW_CONTEXT_MISMATCH"
                    )
                selector_flow = capabilities.get("specialization") == "v0.3"
                pinned = None
                if launch.program.specialization_skill_ids:
                    if (
                        not pinned_body
                        or fingerprint(pinned_body)
                        != working.get("specialization_catalog_fingerprint")
                        or (
                            not selector_flow
                            and data.get("catalog_fingerprint") != fingerprint(pinned_body)
                        )
                    ):
                        raise fail(
                            ErrorCategory.INVALID_OPERATION,
                            "RESEARCH_SKILL_REVIEW_CONTEXT_MISMATCH",
                        )
                    pinned = SkillCatalogSnapshot.model_validate(pinned_body)
                    validate_selection(pinned, refs)
                    if not {ref.skill_id for ref in refs}.issubset(
                        launch.program.specialization_skill_ids
                    ):
                        raise fail(
                            ErrorCategory.AUTHORIZATION_DENIED, "RESEARCH_SKILL_GRANT_CHANGED"
                        )
                if platform_specialization or selector_flow:
                    selector_ref = data.get("selection_operation_ref")
                    if selector_ref:
                        selected_row = await (
                            await cx.execute(
                                "SELECT record FROM pii.operations "
                                "WHERE run_id=%s AND operation_ref=%s",
                                (row["runtime_run_ref"], selector_ref),
                            )
                        ).fetchone()
                        if not selected_row:
                            raise fail(
                                ErrorCategory.INVALID_OPERATION,
                                "RESEARCH_SKILL_SELECTION_RECEIPT_MISMATCH",
                            )
                        selection_operation = RuntimeOperationRecord.model_validate(
                            selected_row["record"]
                        )
                        offered, chosen = validate_platform_skill_receipt(
                            selection_operation, row["runtime_run_ref"]
                        )
                        if (
                            selection_operation.operation_ref != selector_ref
                            or chosen != refs
                            or data.get("catalog_fingerprint")
                            != fingerprint(offered.model_dump(mode="json"))
                            or (
                                pinned is not None
                                and (
                                    offered.responsibility != pinned.responsibility
                                    or offered.task_scope != pinned.task_scope
                                    or not set(offered.definitions).issubset(pinned.definitions)
                                    or not set(offered.approvals).issubset(pinned.approvals)
                                )
                            )
                        ):
                            raise fail(
                                ErrorCategory.INVALID_OPERATION,
                                "RESEARCH_SKILL_REVIEW_CONTEXT_MISMATCH",
                            )
                        pinned = offered
                    else:
                        validate_generic_research_skill_context(
                            pinned,
                            refs,
                            data.get("catalog_fingerprint"),
                            SkillCatalogSnapshot.model_validate(data["empty_catalog"])
                            if "empty_catalog" in data
                            else None,
                        )
                if pinned is not None and (
                    pinned.responsibility != "understand-world"
                    or pinned.task_scope != "investigation"
                ):
                    raise fail(ErrorCategory.INVALID_OPERATION, "RESEARCH_SKILL_SCOPE_MISMATCH")
                expected_investigation = data["investigation_fingerprint"]
            if platform_specialization:
                # Publication consumes the same immutable durable model receipts as
                # Runtime. A configured but empty scope needs no selector receipt.
                for operation_ref, evaluator in (
                    (completion.review.assessment_ref.removesuffix(":review") + ":propose", False),
                    (completion.review.assessment_ref, True),
                ):
                    material_row = await (
                        await cx.execute(
                            "SELECT record FROM pii.operations "
                            "WHERE run_id=%s AND operation_ref=%s",
                            (row["runtime_run_ref"], operation_ref),
                        )
                    ).fetchone()
                    if not material_row:
                        raise fail(
                            ErrorCategory.INVALID_OPERATION,
                            "RESEARCH_SKILL_APPLICATION_RECEIPT_MISMATCH",
                        )
                    material = RuntimeOperationRecord.model_validate(material_row["record"])
                    if (
                        material.agent_run_id != row["runtime_run_ref"]
                        or material.operation_ref != operation_ref
                        or material.kind != OperationKind.MODEL
                        or material.status != OperationStatus.SUCCEEDED
                    ):
                        raise fail(
                            ErrorCategory.INVALID_OPERATION,
                            "RESEARCH_SKILL_APPLICATION_RECEIPT_MISMATCH",
                        )
                    metadata = material.attribution.get("specialization")
                    if not evaluator and refs and metadata is None:
                        raise fail(
                            ErrorCategory.INVALID_OPERATION,
                            "RESEARCH_SKILL_APPLICATION_RECEIPT_MISMATCH",
                        )
                    scopes: list[Any] = [] if metadata is None else [metadata]
                    for application in scopes:
                        if len(scopes) > 8 or not isinstance(application, dict):
                            raise fail(
                                ErrorCategory.INVALID_OPERATION,
                                "RESEARCH_SKILL_APPLICATION_RECEIPT_MISMATCH",
                            )
                        upstream = application.get("upstream_scopes", [])
                        if not isinstance(upstream, list):
                            raise fail(
                                ErrorCategory.INVALID_OPERATION,
                                "RESEARCH_SKILL_APPLICATION_RECEIPT_MISMATCH",
                            )
                        scopes.extend(upstream)
                        selector_ref = application.get("selection_operation_ref")
                        selected_row = await (
                            await cx.execute(
                                "SELECT record FROM pii.operations "
                                "WHERE run_id=%s AND operation_ref=%s",
                                (row["runtime_run_ref"], selector_ref),
                            )
                        ).fetchone()
                        if not selected_row:
                            raise fail(
                                ErrorCategory.INVALID_OPERATION,
                                "RESEARCH_SKILL_SELECTION_RECEIPT_MISMATCH",
                            )
                        selector = RuntimeOperationRecord.model_validate(selected_row["record"])
                        offered, chosen = validate_platform_skill_receipt(
                            selector, row["runtime_run_ref"]
                        )
                        selected_metadata = selector.attribution["specialization"]
                        assert isinstance(selected_metadata, dict)
                        catalog_digest = hashlib.sha256(
                            json.dumps(
                                offered.model_dump(mode="json"),
                                sort_keys=True,
                                separators=(",", ":"),
                            ).encode()
                        ).hexdigest()
                        if (
                            selector.operation_ref != selector_ref
                            or application.get("phase") != "application"
                            or application.get("evaluator") is not evaluator
                            or selected_metadata.get("evaluator") is not evaluator
                            or application.get("responsibility") != offered.responsibility
                            or application.get("task_scope") != offered.task_scope
                            or application.get("catalog_digest") != catalog_digest
                            or application.get("context_ref")
                            != selected_metadata.get("context_ref")
                            or application.get("revision_ref")
                            != selected_metadata.get("revision_ref")
                            or application.get("selected")
                            != [ref.model_dump(mode="json") for ref in chosen]
                            or (
                                not evaluator
                                and offered.responsibility == "understand-world"
                                and offered.task_scope == "investigation"
                                and chosen != refs
                            )
                        ):
                            raise fail(
                                ErrorCategory.INVALID_OPERATION,
                                "RESEARCH_SKILL_APPLICATION_RECEIPT_MISMATCH",
                            )
            continuity_enabled = capabilities.get("world-continuity") == "v0.1"
            if (
                completion.review.assessment_version
                in {
                    "independent-research-review-v0.5",
                    "independent-research-review-v0.6",
                    "independent-research-review-v0.7",
                }
                and not continuity_enabled
            ):
                raise fail(ErrorCategory.INVALID_OPERATION, "WORLD_CONTINUITY_NOT_ADMITTED")
            if continuity_enabled and (
                type(working.get("continuity_epoch")) is not int or "world_context" not in working
            ):
                raise fail(ErrorCategory.INVALID_OPERATION, "WORLD_CONTINUITY_NOT_ASSEMBLED")
            if "world_context" in working or capabilities.get("world-context") == "v0.2":
                consulted = working.get("world_context", [])
                reviewed = (
                    [
                        item.model_dump(mode="json")
                        for item in completion.proposal.world_knowledge.context
                    ]
                    if completion.proposal.world_knowledge
                    else []
                )
                if consulted != reviewed:
                    raise fail(ErrorCategory.INVALID_OPERATION, "WORLD_REVIEW_CONTEXT_MISMATCH")
            current_review = (
                runtime["record"].get("snapshot", {}).get("versions", {}).get("semantic_policy")
                if runtime
                else None
            )
            expected_review = (
                (
                    "independent-research-review-v0.7"
                    if capabilities.get("world-review") == "v0.7"
                    else "independent-research-review-v0.6"
                    if capabilities.get("world-review") == "v0.6"
                    else "independent-research-review-v0.5"
                )
                if continuity_enabled
                else "independent-research-review-v0.4"
                if capabilities.get("world-review") == "v0.4"
                else "independent-research-review-v0.3"
                if completion.proposal.world_knowledge
                else current_review
            )
            if (
                current_review
                in {"independent-research-review-v0.2", "independent-research-review-v0.3"}
                and completion.review.assessment_version != expected_review
            ) or (
                completion.review.assessment_version
                in {
                    "independent-research-review-v0.2",
                    "independent-research-review-v0.3",
                    "independent-research-review-v0.4",
                    "independent-research-review-v0.5",
                    "independent-research-review-v0.6",
                    "independent-research-review-v0.7",
                }
                and completion.review.historical_context_fingerprint != expected_history
            ):
                raise fail(ErrorCategory.INVALID_OPERATION, "RESEARCH_REVIEW_HISTORY_MISMATCH")
            source_rows = await (
                await cx.execute(
                    "SELECT o.body,p.body AS permit FROM pii.research_observations o "
                    "JOIN pii.research_source_permits p USING(owner_scope,run_ref,observation_ref) "
                    "WHERE o.owner_scope=%s AND o.run_ref=%s ORDER BY o.observation_ref",
                    (scope, run_ref),
                )
            ).fetchall()
            if any(
                SourcePermit.model_validate(s["permit"]).expires_at <= utc_now()
                for s in source_rows
            ):
                raise fail(ErrorCategory.AUTHORIZATION_DENIED, "SOURCE_RIGHTS_EXPIRED")
            commit_sources = tuple(SourceObservation.model_validate(s["body"]) for s in source_rows)
            validate_publication_review(
                intent,
                completion.proposal,
                commit_sources,
                completion.review,
                world_knowledge_available=capabilities.get("world-review") == "v0.4",
                focused_scope=focused,
                continuity_review=continuity_enabled,
                investigation_fingerprint=expected_investigation,
                continuity_review_version="v0.7"
                if capabilities.get("world-review") == "v0.7"
                else "v0.6"
                if capabilities.get("world-review") == "v0.6"
                else "v0.5",
            )
            prior = await (
                await cx.execute(
                    "SELECT fingerprint FROM pii.research_completions "
                    "WHERE owner_scope=%s AND run_ref=%s",
                    (scope, run_ref),
                )
            ).fetchone()
            if prior:
                if prior["fingerprint"] != digest:
                    raise fail(ErrorCategory.CONCURRENCY_CONFLICT, "RESEARCH_COMPLETION_CONFLICT")
                if composition is not None:
                    receipt = await (
                        await cx.execute(
                            "SELECT 1 FROM pii.brief_compositions "
                            "WHERE owner_scope=%s AND run_ref=%s",
                            (scope, run_ref),
                        )
                    ).fetchone()
                    if receipt is None:
                        raise fail(
                            ErrorCategory.AUTHORIZATION_DENIED,
                            "COMPLETED_RESEARCH_NOT_COMPOSABLE",
                        )
                    await store_final_brief(
                        cx, scope, run_ref, intent, completion, commit_sources, composition
                    )
                return
            if (
                completion.proposal.outcome.run_ref != run_ref
                or intent.canonical_ref != row["canonical_ref"]
                or intent.version != row["canonical_version"]
            ):
                raise fail(ErrorCategory.INVALID_OPERATION, "RESEARCH_COMPLETION_LINEAGE")
            await cx.execute(
                "INSERT INTO pii.research_completions VALUES(%s,%s,%s,%s)",
                (scope, run_ref, digest, Jsonb(body)),
            )
            if focused is not None:
                return  # Child result belongs exclusively to its originating conversation.
            release_passages = restricted_passages(
                commit_sources,
                (SourcePermit.model_validate(item["permit"]) for item in source_rows),
            )
            narrative = research_narrative(completion.proposal)
            passage_veto = contains_source_passage(narrative, release_passages)
            world_status = (
                "WITHHELD"
                if passage_veto
                else await commit_world(
                    cx,
                    scope,
                    run_ref,
                    completion,
                    continuity_epoch=working["continuity_epoch"] if continuity_enabled else None,
                )
            )
            if composition is not None:
                await store_final_brief(
                    cx, scope, run_ref, intent, completion, commit_sources, composition
                )
            if disposition != "WITHHELD" and world_status not in {"CONFLICT", "WITHHELD"}:
                publication = completion.proposal.model_dump(mode="json")
                await cx.execute(
                    "INSERT INTO pii.research_publications VALUES(%s,%s,%s)",
                    (scope, run_ref, Jsonb(publication)),
                )
                await cx.execute(
                    "UPDATE pii.research_runs SET published_at=now(),publication_fingerprint=%s "
                    "WHERE owner_scope=%s AND run_ref=%s",
                    (fingerprint(publication), scope, run_ref),
                )

    async def recorded_event(
        self, principal: Principal, run_ref: str, event_ref: str
    ) -> ResearchEvent | None:
        await self._private_access(principal, run_ref)
        async with self.database.transaction() as cx:
            await require_source_storage(
                cx, principal, run_ref=run_ref, source_check=self.source_storage_check
            )
            await retained_run(cx, owner_scope(principal), run_ref)
            row = await (
                await cx.execute(
                    "SELECT body FROM pii.research_events "
                    "WHERE owner_scope=%s AND run_ref=%s AND event_ref=%s",
                    (owner_scope(principal), run_ref, event_ref),
                )
            ).fetchone()
        await self._private_access(principal, run_ref)
        return ResearchEvent.model_validate(row["body"]) if row else None

    async def events(self, principal: Principal, run_ref: str) -> tuple[dict[str, Any], ...]:
        await self._private_access(principal, run_ref)
        async with self.database.transaction() as cx:
            await retained_run(cx, owner_scope(principal), run_ref)
            rows = await (
                await cx.execute(
                    "SELECT sequence,body FROM pii.research_events "
                    "WHERE owner_scope=%s AND run_ref=%s "
                    "ORDER BY sequence LIMIT 300",
                    (owner_scope(principal), run_ref),
                )
            ).fetchall()
        await self._private_access(principal, run_ref)
        return tuple({"sequence": row["sequence"], **row["body"]} for row in rows)

    async def reserve(
        self,
        principal: Principal,
        launch: ResearchLaunch,
        operation_ref: str,
        amount: float,
        request_fingerprint: str,
        sequence: RemainingSequence | None = None,
    ) -> None:
        if amount < 0 or not isfinite(amount):
            raise fail(ErrorCategory.INVALID_OPERATION, "RESEARCH_RESERVATION_INVALID")
        program, scope, run_ref = launch.program, owner_scope(principal), launch.admission.run_ref
        async with self.database.transaction() as cx:
            await locked_run(cx, scope, run_ref)
            row = await (
                await cx.execute(
                    "SELECT fingerprint,body FROM pii.research_programs "
                    "WHERE program_ref=%s FOR UPDATE",
                    (program.program_ref,),
                )
            ).fetchone()
            if (
                row is None
                or row["fingerprint"] != fingerprint(program.model_dump(mode="json"))
                or program.expires_at <= utc_now()
            ):
                raise fail(ErrorCategory.AUTHORIZATION_DENIED, "RESEARCH_PROGRAM_NOT_APPROVED")
            # Runtime commits its immutable receipt before programme settlement.
            # A crash between those commits must not make a known charge look
            # unknown or permit another dispatch. Read effective exposure from
            # the exact owner/run/operation/fingerprint receipt without updating
            # a row that would roll back when admission is denied.
            receipt_join = (
                "FROM pii.research_budget_operations b "
                "JOIN pii.research_runs r USING(owner_scope,run_ref) "
                "LEFT JOIN pii.operations o ON o.run_id=r.runtime_run_ref "
                "AND o.operation_ref=b.operation_ref AND o.fingerprint=b.fingerprint "
            )
            effective_cost = (
                "coalesce(b.actual_usd,CASE WHEN o.record->>'status' IN ('SUCCEEDED','FAILED') "
                "AND jsonb_typeof(o.record->'usage'->'cost_usd')='number' "
                "THEN (o.record->'usage'->>'cost_usd')::numeric END,b.reserved_usd)"
            )
            overrun = await (
                await cx.execute(
                    "SELECT 1 "
                    + receipt_join
                    + "WHERE b.program_ref=%s AND "
                    + effective_cost
                    + ">b.reserved_usd LIMIT 1",
                    (program.program_ref,),
                )
            ).fetchone()
            if overrun is not None:
                # Even an old reservation may predate provider dispatch. Freeze
                # every admission; reconciliation reads do not call reserve.
                raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "RESEARCH_PROGRAM_TARIFF_FROZEN")
            # Match PostgreSQL's stored float8 -> numeric normalization on replay.
            prior = await (
                await cx.execute(
                    "SELECT fingerprint,reserved_usd,"
                    "reserved_usd=%s::double precision::numeric AS reservation_matches "
                    "FROM pii.research_budget_operations "
                    "WHERE program_ref=%s AND owner_scope=%s AND run_ref=%s AND operation_ref=%s",
                    (amount, program.program_ref, scope, run_ref, operation_ref),
                )
            ).fetchone()
            if prior:
                if prior["fingerprint"] != request_fingerprint or not prior["reservation_matches"]:
                    raise fail(
                        ErrorCategory.CONCURRENCY_CONFLICT, "RESEARCH_BUDGET_OPERATION_CONFLICT"
                    )
                return
            tail_cost = 0.0
            if sequence is not None:
                sequence = RemainingSequence.model_validate(sequence.model_dump(mode="json"))
                check_sequence_scope(
                    sequence,
                    principal,
                    launch.start.agent_run_id,
                    launch.start.limits,
                    launch.start.versions.model_dump(mode="json"),
                )
                if (
                    sequence.operation_ref != operation_ref
                    or sequence.funding_fingerprint != fingerprint(program.model_dump(mode="json"))
                ):
                    raise fail(ErrorCategory.INVALID_OPERATION, "SEQUENCE_FUNDING_MISMATCH")
                tail_cost = sequence.tail_cost_usd
            used = await (
                await cx.execute(
                    "SELECT coalesce(sum("
                    + effective_cost
                    + "),0) AS exposure "
                    + receipt_join
                    + "WHERE b.program_ref=%s",
                    (program.program_ref,),
                )
            ).fetchone()
            released = await (
                await cx.execute(
                    "SELECT 1 FROM pii.research_uat_releases WHERE program_ref=%s",
                    (program.program_ref,),
                )
            ).fetchone()
            ceiling = program.approved_budget_usd - (
                program.uat_reserve_usd if released is None else 0
            )
            if used is None or float(used["exposure"]) + amount + tail_cost > ceiling:
                raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "RESEARCH_PROJECT_BUDGET_LIMIT")
            await cx.execute(
                "INSERT INTO pii.research_budget_operations(program_ref,owner_scope,run_ref,"
                "operation_ref,fingerprint,reserved_usd) VALUES(%s,%s,%s,%s,%s,%s)",
                (program.program_ref, scope, run_ref, operation_ref, request_fingerprint, amount),
            )

    async def settle(
        self,
        principal: Principal,
        launch: ResearchLaunch,
        operation_ref: str,
        amount: float,
    ) -> None:
        if amount < 0 or not isfinite(amount):
            raise fail(ErrorCategory.INVALID_OPERATION, "RESEARCH_SETTLEMENT_INVALID")
        async with self.database.transaction() as cx:
            scope, run_ref = owner_scope(principal), launch.admission.run_ref
            # Share the programme lock with reserve: a committed tariff breach
            # must be visible before another operation can be admitted.
            await cx.execute(
                "SELECT 1 FROM pii.research_programs WHERE program_ref=%s FOR UPDATE",
                (launch.program.program_ref,),
            )
            row = await (
                await cx.execute(
                    "SELECT reserved_usd,actual_usd,"
                    "actual_usd=%s::double precision::numeric AS actual_matches "
                    "FROM pii.research_budget_operations "
                    "WHERE program_ref=%s AND owner_scope=%s AND run_ref=%s "
                    "AND operation_ref=%s FOR UPDATE",
                    (amount, launch.program.program_ref, scope, run_ref, operation_ref),
                )
            ).fetchone()
            if row is None or (row["actual_usd"] is not None and not row["actual_matches"]):
                raise fail(ErrorCategory.CONCURRENCY_CONFLICT, "RESEARCH_SETTLEMENT_CONFLICT")
            await cx.execute(
                "UPDATE pii.research_budget_operations SET actual_usd=%s "
                "WHERE program_ref=%s AND owner_scope=%s AND run_ref=%s AND operation_ref=%s",
                (amount, launch.program.program_ref, scope, run_ref, operation_ref),
            )
        if amount > float(row["reserved_usd"]):
            raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "RESEARCH_TARIFF_EXCEEDED")
