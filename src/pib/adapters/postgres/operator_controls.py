"""PostgreSQL provider configuration. Existing financial mechanisms are untouched."""

import builtins
from typing import Any

from psycopg.types.json import Jsonb
from pydantic import ValidationError

from pib.adapters.postgres.database import Database
from pib.application.models import ProductError
from pib.application.provider_administration import (
    PROVIDERS,
    SUPPORTED_MODELS,
    ProviderConfigurationBatch,
    ProviderControlUpdate,
    is_admin,
)
from pib.core.errors import ErrorCategory
from pib.identity.models import Principal
from pib.runtime.policy import fail


class PostgresOperatorProviderControls:
    def __init__(self, database: Database) -> None:
        self.database = database

    @staticmethod
    def projection(row: dict[str, Any]) -> dict[str, Any]:
        return {
            "provider": row["provider"],
            "enabled": row["enabled"],
            "budget_usd": format(row["budget_usd"].normalize(), "f"),
            "model_id": row["model_id"],
            "version": row["version"],
            "updated_by": row["updated_by"],
            "updated_at": row["updated_at"].isoformat(),
        }

    async def list(self, principal: Principal) -> dict[str, Any]:
        if not is_admin(principal):
            raise ProductError("NOT_FOUND")
        async with self.database.transaction() as cx:
            rows = await (
                await cx.execute("SELECT * FROM pii.provider_administration ORDER BY provider")
            ).fetchall()
        return {
            "items": [self.projection(row) for row in rows],
            "supported_models": builtins.list(SUPPORTED_MODELS),
        }

    async def current(self, provider: str) -> dict[str, Any]:
        async with self.database.transaction() as cx:
            row = await (
                await cx.execute(
                    "SELECT * FROM pii.provider_administration WHERE provider=%s",
                    (provider,),
                )
            ).fetchone()
        if row is None:
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "PROVIDER_UNAVAILABLE")
        return row

    async def require_enabled(self, provider: str, *, model_id: str | None = None) -> None:
        row = await self.current(provider)
        if not row["enabled"]:
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "PROVIDER_DISABLED")
        if provider == "openai" and (
            model_id not in SUPPORTED_MODELS or model_id != row["model_id"]
        ):
            raise fail(ErrorCategory.VERSION_INCOMPATIBLE, "PROVIDER_MODEL_CHANGED_OR_UNSELECTED")

    async def eligible(self) -> builtins.list[dict[str, Any]]:
        async with self.database.transaction() as cx:
            return await (
                await cx.execute("SELECT * FROM pii.provider_administration WHERE enabled")
            ).fetchall()

    async def update(
        self, principal: Principal, provider: str, value: ProviderControlUpdate
    ) -> dict[str, Any]:
        if not is_admin(principal):
            raise ProductError("NOT_FOUND")
        if provider not in PROVIDERS or (
            value.model_id is not None
            and (provider != "openai" or value.model_id not in SUPPORTED_MODELS)
        ):
            raise ProductError("INVALID_REQUEST")
        async with self.database.transaction() as cx:
            before = await (
                await cx.execute(
                    "SELECT * FROM pii.provider_administration WHERE provider=%s FOR UPDATE",
                    (provider,),
                )
            ).fetchone()
            if before is None:
                raise ProductError("NOT_FOUND")
            if before["version"] != value.expected_version:
                raise ProductError("CONFLICT")
            after = await (
                await cx.execute(
                    "UPDATE pii.provider_administration SET enabled=%s,budget_usd=%s,model_id=%s,"
                    "version=version+1,updated_by=%s,updated_at=clock_timestamp() "
                    "WHERE provider=%s RETURNING *",
                    (value.enabled, value.budget_usd, value.model_id, principal.user_id, provider),
                )
            ).fetchone()
            assert after is not None
            await cx.execute(
                "INSERT INTO pii.operator_provider_control_audit(provider,operation,actor,"
                "previous_version,next_version,previous_policy,next_policy) "
                "VALUES(%s,'provider',%s,%s,%s,%s,%s)",
                (
                    provider,
                    principal.user_id,
                    before["version"],
                    after["version"],
                    Jsonb(self.projection(before)),
                    Jsonb(self.projection(after)),
                ),
            )
        return self.projection(after)

    async def batch(
        self, principal: Principal, value: ProviderConfigurationBatch
    ) -> dict[str, Any]:
        if not is_admin(principal):
            raise ProductError("NOT_FOUND")
        # Validate the complete closed request before opening the transaction.
        try:
            value = ProviderConfigurationBatch.model_validate(value.model_dump(exclude_unset=True))
        except ValidationError:
            raise ProductError("INVALID_REQUEST") from None
        changed = []
        async with self.database.transaction() as cx:
            planned = []
            # Stable lock ordering also makes overlapping multi-provider batches safe.
            for patch in sorted(value.updates, key=lambda item: item.provider):
                before = await (
                    await cx.execute(
                        "SELECT * FROM pii.provider_administration WHERE provider=%s FOR UPDATE",
                        (patch.provider,),
                    )
                ).fetchone()
                if before is None:
                    raise ProductError("NOT_FOUND")
                if before["version"] != patch.expected_version:
                    raise ProductError("CONFLICT")
                edits = patch.model_dump(
                    exclude_unset=True, exclude={"provider", "expected_version"}
                )
                # Preserve every field not explicitly edited, including historical fractional
                # budgets. New budget submissions themselves must be whole dollars.
                after_values = {
                    key: edits.get(key, before[key])
                    for key in ("enabled", "budget_usd", "model_id")
                }
                if any(after_values[key] != before[key] for key in after_values):
                    planned.append((before, after_values))
            # All revisions and inputs are checked before the first UPDATE/audit.
            for before, fields in planned:
                after = await (
                    await cx.execute(
                        "UPDATE pii.provider_administration SET "
                        "enabled=%s,budget_usd=%s,model_id=%s,"
                        "version=version+1,updated_by=%s,updated_at=clock_timestamp() "
                        "WHERE provider=%s RETURNING *",
                        (
                            fields["enabled"],
                            fields["budget_usd"],
                            fields["model_id"],
                            principal.user_id,
                            before["provider"],
                        ),
                    )
                ).fetchone()
                assert after is not None
                await cx.execute(
                    "INSERT INTO pii.operator_provider_control_audit(provider,operation,actor,"
                    "previous_version,next_version,previous_policy,next_policy) "
                    "VALUES(%s,'provider',%s,%s,%s,%s,%s)",
                    (
                        before["provider"],
                        principal.user_id,
                        before["version"],
                        after["version"],
                        Jsonb(self.projection(before)),
                        Jsonb(self.projection(after)),
                    ),
                )
                changed.append(self.projection(after))
        return {"items": changed}
