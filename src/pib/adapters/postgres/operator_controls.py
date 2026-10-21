"""Minimal operator-facing provider and budget controls.

All defaults are deny/zero. Authenticated operator roles are trusted only when
attached by the platform IAM adapter, never supplied in a request body.
"""
from decimal import Decimal
from typing import Any

from psycopg.types.json import Jsonb
from pydantic import Field

from pib.adapters.postgres.database import Database
from pib.application.models import ProductError
from pib.core.types import Contract
from pib.identity.models import Principal
from pib.core.errors import ErrorCategory
from pib.runtime.policy import fail

MAX_CONFIGURED_USD = Decimal("1000000.000000")


class ProviderControlUpdate(Contract):
    expected_version: int = Field(ge=0)
    enabled: bool = False
    automatic_paid_execution: bool = False
    max_operation_usd: Decimal = Field(default=Decimal("0"), ge=0)
    aggregate_budget_usd: Decimal = Field(default=Decimal("0"), ge=0)
    credential_reference: str | None = Field(default=None, max_length=512)

    def bounded(self) -> None:
        if (
            self.max_operation_usd > MAX_CONFIGURED_USD
            or self.aggregate_budget_usd > MAX_CONFIGURED_USD
        ):
            raise ProductError("INVALID_REQUEST")
        if self.credential_reference is not None and not self.credential_reference.startswith(
            ("aws-secretsmanager://", "vault://")
        ):
            raise ProductError("INVALID_REQUEST")


def is_operator(principal: Principal) -> bool:
    # Roles must originate from the signed/authenticated PlatformIAM user record.
    return "ADMIN" in principal.roles or "OPERATOR" in principal.roles


class PostgresOperatorProviderControls:
    def __init__(self, database: Database) -> None:
        self.database = database

    @staticmethod
    def projection(row: dict[str, Any]) -> dict[str, Any]:
        return {
            "provider": row["provider"],
            "operation": row["operation"],
            "enabled": row["enabled"],
            "automatic_paid_execution": row["automatic_paid_execution"],
            "max_operation_usd": str(row["max_operation_usd"]),
            "aggregate_budget_usd": str(row["aggregate_budget_usd"]),
            "spent_usd": str(row["spent_usd"]),
            "reserved_usd": str(row["reserved_usd"]),
            "version": row["version"],
            "credential_reference": row["credential_reference"],
        }

    async def list(self, principal: Principal) -> dict[str, Any]:
        if not is_operator(principal):
            raise ProductError("NOT_FOUND")
        async with self.database.transaction() as cx:
            rows = await (
                await cx.execute(
                    "SELECT provider,operation,enabled,automatic_paid_execution,"
                    "max_operation_usd,aggregate_budget_usd,spent_usd,reserved_usd,"
                    "version,credential_reference "
                    "FROM pii.operator_provider_controls ORDER BY provider,operation"
                )
            ).fetchall()
        return {"items": [self.projection(row) for row in rows]}

    async def update(
        self,
        principal: Principal,
        provider: str,
        operation: str,
        value: ProviderControlUpdate,
    ) -> dict[str, Any]:
        if not is_operator(principal):
            raise ProductError("NOT_FOUND")
        value.bounded()
        if value.enabled and value.automatic_paid_execution and (
            value.max_operation_usd == 0 or value.aggregate_budget_usd == 0
        ):
            raise ProductError("INVALID_REQUEST")
        async with self.database.transaction() as cx:
            old = await (
                await cx.execute(
                    "SELECT * FROM pii.operator_provider_controls "
                    "WHERE provider=%s AND operation=%s FOR UPDATE",
                    (provider, operation),
                )
            ).fetchone()
            if old is None:
                raise ProductError("NOT_FOUND")
            if old["version"] != value.expected_version:
                raise ProductError("CONFLICT")
            updated = await (
                await cx.execute(
                    "UPDATE pii.operator_provider_controls SET "
                    "enabled=%s,automatic_paid_execution=%s,max_operation_usd=%s,"
                    "aggregate_budget_usd=%s,credential_reference=%s,"
                    "version=version+1,updated_by=%s,updated_at=clock_timestamp() "
                    "WHERE provider=%s AND operation=%s RETURNING *",
                    (
                        value.enabled,
                        value.automatic_paid_execution,
                        value.max_operation_usd,
                        value.aggregate_budget_usd,
                        value.credential_reference,
                        principal.user_id,
                        provider,
                        operation,
                    ),
                )
            ).fetchone()
            assert updated is not None
            await cx.execute(
                "INSERT INTO pii.operator_provider_control_audit "
                "(provider,operation,actor,previous_version,next_version,"
                "previous_policy,next_policy) VALUES(%s,%s,%s,%s,%s,%s,%s)",
                (
                    provider,
                    operation,
                    principal.user_id,
                    old["version"],
                    updated["version"],
                    Jsonb(self.projection(old)),
                    Jsonb(self.projection(updated)),
                ),
            )
            return self.projection(updated)

    async def reserve(
        self,
        provider: str,
        operation: str,
        operation_ref: str,
        amount: Decimal | None = None,
        *,
        owner_scope: str = "GLOBAL",
        task_ref: str = "GLOBAL",
    ) -> None:
        """Atomic once-only paid dispatch permission; default absent/zero denies."""
        if len(operation_ref) > 256:
            raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "OPERATOR_BUDGET_INVALID")
        async with self.database.transaction() as cx:
            row = await (
                await cx.execute(
                    "SELECT * FROM pii.operator_provider_controls "
                    "WHERE provider=%s AND operation=%s FOR UPDATE",
                    (provider, operation),
                )
            ).fetchone()
            if row is None or not row["enabled"] or not row["automatic_paid_execution"]:
                raise fail(ErrorCategory.AUTHORIZATION_DENIED, "OPERATOR_PROVIDER_DISABLED")
            if amount is None:
                amount = row["max_operation_usd"]
            if amount <= 0 or amount > MAX_CONFIGURED_USD:
                raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "OPERATOR_BUDGET_INVALID")
            if (
                amount > row["max_operation_usd"]
                or row["spent_usd"] + row["reserved_usd"] + amount
                > row["aggregate_budget_usd"]
            ):
                raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "OPERATOR_BUDGET_EXHAUSTED")
            prior = await (
                await cx.execute(
                    "SELECT 1 FROM pii.operator_provider_usage WHERE operation_ref=%s",
                    (operation_ref,),
                )
            ).fetchone()
            if prior is not None:
                # A prior charged or ambiguous operation cannot redispatch.
                raise fail(ErrorCategory.CONCURRENCY_CONFLICT, "OPERATOR_OPERATION_ALREADY_RECORDED")
            await cx.execute(
                "INSERT INTO pii.operator_provider_usage "
                "(operation_ref,provider,operation,owner_scope,task_ref,"
                "reserved_usd,state,policy_version) "
                "VALUES(%s,%s,%s,%s,%s,%s,'RESERVED',%s)",
                (operation_ref, provider, operation, owner_scope, task_ref, amount, row["version"]),
            )
            await cx.execute(
                "UPDATE pii.operator_provider_controls SET reserved_usd=reserved_usd+%s "
                "WHERE provider=%s AND operation=%s",
                (amount, provider, operation),
            )

    async def settle(
        self,
        operation_ref: str,
        actual_cost_usd: Decimal | None,
    ) -> None:
        """Unknown provider charges retain the reservation until reconciliation."""
        async with self.database.transaction() as cx:
            usage = await (
                await cx.execute(
                    "SELECT * FROM pii.operator_provider_usage "
                    "WHERE operation_ref=%s FOR UPDATE",
                    (operation_ref,),
                )
            ).fetchone()
            if usage is None or usage["state"] != "RESERVED":
                raise fail(ErrorCategory.INVALID_OPERATION, "OPERATOR_SETTLEMENT_INVALID")
            if actual_cost_usd is None:
                await cx.execute(
                    "UPDATE pii.operator_provider_usage SET state='UNRESOLVED',"
                    "updated_at=clock_timestamp() WHERE operation_ref=%s",
                    (operation_ref,),
                )
                return
            if actual_cost_usd < 0 or actual_cost_usd > MAX_CONFIGURED_USD:
                raise fail(ErrorCategory.INVALID_OPERATION, "OPERATOR_USAGE_INVALID")
            await cx.execute(
                "UPDATE pii.operator_provider_controls SET "
                "reserved_usd=reserved_usd-%s,spent_usd=spent_usd+%s "
                "WHERE provider=%s AND operation=%s",
                (usage["reserved_usd"], actual_cost_usd, usage["provider"], usage["operation"]),
            )
            await cx.execute(
                "UPDATE pii.operator_provider_usage SET state='SETTLED',settled_usd=%s,"
                "updated_at=clock_timestamp() WHERE operation_ref=%s",
                (actual_cost_usd, operation_ref),
            )
