"""Application-owned research content fences over the domain-neutral Runtime."""

from collections.abc import Awaitable, Callable
from inspect import isawaitable

from pib.adapters.postgres.capabilities import PostgresCapabilities
from pib.adapters.postgres.database import owner_scope
from pib.adapters.postgres.runtime import Connection, PostgresRuntimeRepository
from pib.application.models import ProductError
from pib.core.errors import ErrorCategory
from pib.core.snapshots import ResearchSourceBinding
from pib.identity.models import Principal
from pib.persistence.research_execution import SourcePermit, utc_now
from pib.runtime.policy import fail
from pib.runtime.records import AgentRunRecord, RuntimeOperationRecord
from pib.tools.research import InspectionResult

STORAGE_DENIED = "RESEARCH_CONTENT_STORAGE_DENIED"
CAPABILITY_DENIED = "RESEARCH_CAPABILITY_DISABLED"
SourceDependency = SourcePermit | InspectionResult
SourceCheck = Callable[[SourceDependency], Awaitable[None] | None]
AdmissionCheck = Callable[[Connection, SourceDependency], Awaitable[None]]


def metadata_dependency(result: InspectionResult) -> bool:
    """Only an explicit authority-bearing failed menu opts into retained-content checks."""
    return result.metadata_version is not None


async def require_source_storage(
    cx: Connection,
    principal: Principal,
    *,
    run_ref: str | None = None,
    runtime_run_ref: str | None = None,
    incoming: tuple[SourceDependency, ...] = (),
    source_check: SourceCheck | None = None,
    admission_check: AdmissionCheck | None = None,
    historical: bool = False,
    metadata_only: bool = False,
) -> None:
    """Short fence before run locks; only internal configuration/SQL checks."""
    try:
        settings = await PostgresCapabilities.in_transaction(cx, fence=True)
    except ProductError:
        raise fail(ErrorCategory.AUTHORIZATION_DENIED, STORAGE_DENIED) from None
    dependencies = await (
        await cx.execute(
            "SELECT EXISTS(SELECT 1 FROM pii.personal_research_bindings b "
            "WHERE b.owner_scope=r.owner_scope AND b.run_ref=r.run_ref) AS personal, "
            "EXISTS(SELECT 1 FROM pii.world_dependencies d WHERE d.owner_scope=r.owner_scope "
            "AND d.consumer_run_ref=r.run_ref) AS world, "
            "a.capability_dependencies AS attention, "
            "r.admission->'source_binding' AS source_binding "
            "FROM pii.research_runs r LEFT JOIN pii.attention_admissions a "
            "ON a.owner_scope=r.owner_scope AND a.runtime_run_ref=r.runtime_run_ref "
            "WHERE r.owner_scope=%s AND (r.run_ref=%s OR r.runtime_run_ref=%s)",
            (owner_scope(principal), run_ref, runtime_run_ref),
        )
    ).fetchall()
    for dependency in dependencies:
        attention = dependency["attention"]
        if not historical and (
            (dependency["personal"] and not settings.enable_personalized_research)
            or (dependency["world"] and not settings.enable_world_knowledge)
            or (attention is not None and not settings.enable_attention_intelligence)
            or (
                attention
                and attention.get("personal")
                and not settings.enable_personalized_research
            )
            or (attention and attention.get("world") and not settings.enable_world_knowledge)
            or (attention and attention.get("feedback") and not settings.enable_feedback_adaptation)
        ):
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, CAPABILITY_DENIED)
        for ref in () if historical else (attention or {}).get("feedback_refs", []):
            admitted = await (
                await cx.execute(
                    "SELECT pii.feedback_adaptation_admitted(%s,%s) AS live",
                    (owner_scope(principal), ref),
                )
            ).fetchone()
            if not admitted or not admitted["live"]:
                raise fail(ErrorCategory.AUTHORIZATION_DENIED, CAPABILITY_DENIED)
    incoming = tuple(type(p).model_validate_json(p.model_dump_json()) for p in incoming)
    rows = (
        ()
        if metadata_only
        else await (
            await cx.execute(
                "SELECT p.body FROM pii.research_source_permits p JOIN pii.research_runs r "
                "USING(owner_scope,run_ref) WHERE r.owner_scope=%s "
                "AND (r.run_ref=%s OR r.runtime_run_ref=%s)",
                (owner_scope(principal), run_ref, runtime_run_ref),
            )
        ).fetchall()
    )
    receipts = await (
        await cx.execute(
            "SELECT o.record->'result'->'content' AS content FROM pii.operations o "
            "JOIN pii.research_runs r ON r.runtime_run_ref=o.run_id "
            "WHERE r.owner_scope=%s AND (r.run_ref=%s OR r.runtime_run_ref=%s) "
            "AND o.record->>'kind'='TOOL' AND o.record->>'status'='SUCCEEDED' "
            "AND o.record->'attribution'->>'tool'='research.inspect'",
            (owner_scope(principal), run_ref, runtime_run_ref),
        )
    ).fetchall()
    # A successful inspection receipt precedes SourcePermit persistence. It is
    # already an authoritative content dependency for later prompts/checkpoints.
    receipt_permits: list[SourceDependency] = []
    for row in receipts:
        inspected = InspectionResult.model_validate(row["content"])
        if inspected.status == "OK" and not metadata_only:
            receipt_permits.append(inspection_permit(inspected))
        elif metadata_dependency(inspected):
            receipt_permits.append(inspected)
    permits = (
        tuple(SourcePermit.model_validate(row["body"]) for row in rows)
        + tuple(receipt_permits)
        + incoming
    )
    for permit in permits:
        binding_data = dependencies[0].get("source_binding") if dependencies else None
        binding = ResearchSourceBinding.model_validate(binding_data) if binding_data else None
        if (
            permit.snapshot is not None
            and (
                binding is None
                or binding.mode != "SNAPSHOT"
                or permit.snapshot.release_sha256 != binding.release_sha256
            )
            or binding is not None
            and binding.mode == "SNAPSHOT"
            and permit.snapshot is None
        ):
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "SOURCE_BINDING_DIFFERS")
        if permit in incoming and admission_check is not None:
            await admission_check(cx, permit)
        metadata = isinstance(permit, InspectionResult)
        deadline = (
            permit.retention_until if isinstance(permit, InspectionResult) else permit.expires_at
        )
        if deadline is None or deadline <= utc_now():
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, STORAGE_DENIED)
        if isinstance(permit, InspectionResult) and (
            permit.status != "UNAVAILABLE"
            or permit.failure_category != "SECTION_UNAVAILABLE"
            or permit.observation is not None
            or not permit.sections
            or not permit.source_lineage
            or len(permit.source_lineage) != len(permit.lineage_rights_refs)
            or permit.final_url != permit.source_lineage[-1]
            or permit.rights_ref != permit.lineage_rights_refs[-1]
            or source_check is None
        ):
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, STORAGE_DENIED)
        if source_check is not None:
            checked = source_check(permit)
            if isawaitable(checked):
                await checked
        lineage = tuple(str(url) for url in permit.source_lineage)
        stores = tuple(p for p in permit.operation_permissions if p.operation == "store")
        if permit in incoming or metadata:
            for permission in permit.operation_permissions:
                if permission.basis == "ADMIN_PUBLIC" and not getattr(
                    settings,
                    {
                        "fetch": "allow_fetch_all_public",
                        "inspect": "allow_inspect_all_public",
                        "store": "allow_store_all_public",
                    }[permission.operation],
                ):
                    raise fail(ErrorCategory.AUTHORIZATION_DENIED, STORAGE_DENIED)
        if any(p.basis == "ADMIN_PUBLIC" for p in permit.operation_permissions):
            if (
                source_check is None
                or not permit.source_lineage
                or len(stores) != len(lineage)
                or len(permit.operation_permissions) != 3 * len(lineage)
                or {(str(p.source_url), p.operation) for p in permit.operation_permissions}
                != {
                    (url, operation)
                    for url in lineage
                    for operation in ("fetch", "inspect", "store")
                }
                or len(set(str(p.source_url) for p in stores)) != len(stores)
                or {(str(p.source_url), p.authorization_ref) for p in stores}
                != set(zip(lineage, permit.lineage_rights_refs, strict=True))
            ):
                raise fail(ErrorCategory.AUTHORIZATION_DENIED, STORAGE_DENIED)
            for permission in stores:
                if permission.basis == "ADMIN_PUBLIC" and (
                    permit.display_excerpt
                    or permission.admin_settings_version is None
                    or permission.authorization_ref
                    != f"admin-public:v0.1:{permission.admin_settings_version}:store"
                ):
                    raise fail(ErrorCategory.AUTHORIZATION_DENIED, STORAGE_DENIED)
        if (
            not historical
            and any(p.basis == "ADMIN_PUBLIC" for p in stores)
            and not settings.allow_store_all_public
        ):
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, STORAGE_DENIED)


def inspection_permit(result: InspectionResult) -> SourcePermit:
    if result.observation is None or result.retention_until is None or result.rights_ref is None:
        raise fail(ErrorCategory.AUTHORIZATION_DENIED, STORAGE_DENIED)
    return SourcePermit(
        snapshot=result.snapshot,
        pdf=result.pdf,
        extraction_version=result.extraction_version,
        observation_ref=result.observation.observation_ref,
        rights_ref=result.rights_ref,
        expires_at=result.retention_until,
        display_excerpt=result.display_excerpt,
        operation_permissions=result.operation_permissions,
        offset=result.text_offset or 0,
        source_type=result.source_type or "text",
        truncated=result.truncated,
        attribution_notice=result.attribution_notice,
        license_url=result.license_url,
        source_mapping_url=result.source_mapping_url,
        acquisition_origin=result.acquisition_origin,
        source_lineage=tuple(str(url) for url in result.source_lineage),
        lineage_rights_refs=result.lineage_rights_refs,
    )


class PostgresResearchRuntimeRepository(PostgresRuntimeRepository):
    source_admission_check: AdmissionCheck | None = None
    source_check: SourceCheck | None = None

    async def _operation_boundary(
        self,
        connection: Connection,
        principal: Principal,
        operation: RuntimeOperationRecord,
        *,
        finishing: bool,
    ) -> None:
        prior = await (
            await connection.execute(
                "SELECT record FROM pii.operations WHERE run_id=%s AND operation_ref=%s",
                (operation.agent_run_id, operation.operation_ref),
            )
        ).fetchone()
        if prior:
            original = RuntimeOperationRecord.model_validate(prior["record"])
            if (finishing and original == operation) or (
                not finishing
                and original.status == "SUCCEEDED"
                and original.request_fingerprint == operation.request_fingerprint
                and original.kind == operation.kind
            ):
                return  # Exact existing receipt recovery writes no new source body.
        # Failure/financial settlement carries no new result body. Keep original
        # admitted snapshots/fingerprints and genuine charges even after disable.
        if finishing and operation.result is None:
            return
        incoming: tuple[SourceDependency, ...] = ()
        if operation.attribution.get("tool") == "research.inspect" and operation.result is not None:
            result = InspectionResult.model_validate(operation.result.get("content"))
            if result.status == "OK":
                incoming = (inspection_permit(result),)
            elif metadata_dependency(result):
                incoming = (result,)
        await require_source_storage(
            connection,
            principal,
            runtime_run_ref=operation.agent_run_id,
            incoming=incoming,
            source_check=self.source_check,
            admission_check=self.source_admission_check,
        )

    async def _checkpoint_boundary(self, connection: Connection, record: AgentRunRecord) -> None:
        recovery = False
        if record.snapshot.status == "FAILED":
            previous = await (
                await connection.execute(
                    "SELECT record FROM pii.runs WHERE run_id=%s",
                    (record.snapshot.agent_run_id,),
                )
            ).fetchone()
            if previous and previous["record"]["working_state"] == record.working_state:
                return  # Ordinary controlled failure preserves prior admitted content.
        previous = await (
            await connection.execute(
                "SELECT x.record,EXISTS(SELECT 1 FROM pii.research_completions c "
                "JOIN pii.research_runs r USING(owner_scope,run_ref) "
                "WHERE r.runtime_run_ref=x.run_id AND r.owner_scope=%s) AS completed "
                "FROM pii.runs x WHERE x.run_id=%s",
                (owner_scope(record.principal), record.snapshot.agent_run_id),
            )
        ).fetchone()
        if previous and previous["completed"]:
            original_state = previous["record"]["working_state"]
            next_state = dict(record.working_state)
            step_ref = next_state.pop("runtime_step_ref", None)
            original_body = {k: v for k, v in original_state.items() if k != "runtime_step_ref"}
            recovery = original_body == next_state and (
                step_ref is None
                or step_ref == "research-action:" + str(next_state.get("iteration"))
            )
        await require_source_storage(
            connection,
            record.principal,
            runtime_run_ref=record.snapshot.agent_run_id,
            source_check=self.source_check,
            historical=recovery,
        )
