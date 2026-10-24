"""Application-owned research content fences over the domain-neutral Runtime."""

from collections.abc import Callable

from pib.adapters.postgres.capabilities import PostgresCapabilities
from pib.adapters.postgres.database import owner_scope
from pib.adapters.postgres.runtime import Connection, PostgresRuntimeRepository
from pib.application.models import ProductError
from pib.core.errors import ErrorCategory
from pib.identity.models import Principal
from pib.persistence.research_execution import SourcePermit, utc_now
from pib.runtime.policy import fail
from pib.runtime.records import AgentRunRecord, RuntimeOperationRecord
from pib.tools.research import InspectionResult

STORAGE_DENIED = "RESEARCH_CONTENT_STORAGE_DENIED"
SourceCheck = Callable[[SourcePermit], None]


async def require_source_storage(
    cx: Connection,
    principal: Principal,
    *,
    run_ref: str | None = None,
    runtime_run_ref: str | None = None,
    incoming: tuple[SourcePermit, ...] = (),
    source_check: SourceCheck | None = None,
) -> None:
    """Short fence before run locks; only internal configuration/SQL checks."""
    try:
        settings = await PostgresCapabilities.in_transaction(cx, fence=True)
    except ProductError:
        raise fail(ErrorCategory.AUTHORIZATION_DENIED, STORAGE_DENIED) from None
    incoming = tuple(SourcePermit.model_validate_json(p.model_dump_json()) for p in incoming)
    rows = await (
        await cx.execute(
            "SELECT p.body FROM pii.research_source_permits p JOIN pii.research_runs r "
            "USING(owner_scope,run_ref) WHERE r.owner_scope=%s "
            "AND (r.run_ref=%s OR r.runtime_run_ref=%s)",
            (owner_scope(principal), run_ref, runtime_run_ref),
        )
    ).fetchall()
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
    receipt_permits = []
    for row in receipts:
        inspected = InspectionResult.model_validate(row["content"])
        if inspected.status == "OK":
            receipt_permits.append(inspection_permit(inspected))
    permits = (
        tuple(SourcePermit.model_validate(row["body"]) for row in rows)
        + tuple(receipt_permits)
        + incoming
    )
    for permit in permits:
        if permit.expires_at <= utc_now():
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, STORAGE_DENIED)
        if source_check is not None:
            source_check(permit)
        stores = tuple(p for p in permit.operation_permissions if p.operation == "store")
        if permit in incoming:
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
                or len(stores) != len(permit.source_lineage)
                or len(permit.operation_permissions) != 3 * len(permit.source_lineage)
                or {(str(p.source_url), p.operation) for p in permit.operation_permissions}
                != {
                    (url, operation)
                    for url in permit.source_lineage
                    for operation in ("fetch", "inspect", "store")
                }
                or len(set(str(p.source_url) for p in stores)) != len(stores)
                or {(str(p.source_url), p.authorization_ref) for p in stores}
                != set(zip(permit.source_lineage, permit.lineage_rights_refs, strict=True))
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
        if any(p.basis == "ADMIN_PUBLIC" for p in stores) and not settings.allow_store_all_public:
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, STORAGE_DENIED)


def inspection_permit(result: InspectionResult) -> SourcePermit:
    if result.observation is None or result.retention_until is None or result.rights_ref is None:
        raise fail(ErrorCategory.AUTHORIZATION_DENIED, STORAGE_DENIED)
    return SourcePermit(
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
        incoming: tuple[SourcePermit, ...] = ()
        if operation.attribution.get("tool") == "research.inspect" and operation.result is not None:
            result = InspectionResult.model_validate(operation.result.get("content"))
            if result.status == "OK":
                incoming = (inspection_permit(result),)
        await require_source_storage(
            connection,
            principal,
            runtime_run_ref=operation.agent_run_id,
            incoming=incoming,
            source_check=self.source_check,
        )

    async def _checkpoint_boundary(self, connection: Connection, record: AgentRunRecord) -> None:
        if record.snapshot.status == "FAILED":
            previous = await (
                await connection.execute(
                    "SELECT record FROM pii.runs WHERE run_id=%s",
                    (record.snapshot.agent_run_id,),
                )
            ).fetchone()
            if previous and previous["record"]["working_state"] == record.working_state:
                return  # Ordinary controlled failure preserves prior admitted content.
        await require_source_storage(
            connection,
            record.principal,
            runtime_run_ref=record.snapshot.agent_run_id,
            source_check=self.source_check,
        )
