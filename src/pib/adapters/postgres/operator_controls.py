"""PostgreSQL provider configuration. Existing financial mechanisms are untouched."""

import builtins
from typing import Any

from psycopg.types.json import Jsonb
from pydantic import ValidationError

from pib.adapters.postgres.database import Database
from pib.application.model_catalog import CATALOG_VERSION, MODELS_BY_PROVIDER, supported_model
from pib.application.models import ProductError
from pib.application.provider_administration import (
    PROVIDERS,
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
            selection = await (
                await cx.execute("SELECT * FROM pii.active_llm_configuration WHERE singleton")
            ).fetchone()
        if selection is None:
            raise ProductError("UNAVAILABLE")
        return {
            "items": [self.projection(row) for row in rows],
            "supported_models": {
                key: builtins.list(models) for key, models in MODELS_BY_PROVIDER.items()
            },
            "catalog_version": CATALOG_VERSION,
            "active_llm": self.selection_projection(selection),
        }

    @staticmethod
    def selection_projection(row: dict[str, Any]) -> dict[str, Any]:
        return {
            "provider": row["provider"],
            "version": row["version"],
            "updated_by": row["updated_by"],
            "updated_at": row["updated_at"].isoformat(),
        }

    async def active(self) -> dict[str, Any]:
        """One database snapshot; never cache a selector across attempts."""
        async with self.database.transaction() as cx:
            row = await (
                await cx.execute(
                    "SELECT p.*, a.version AS selection_version "
                    "FROM pii.active_llm_configuration a "
                    "JOIN pii.provider_administration p ON p.provider=a.provider WHERE a.singleton"
                )
            ).fetchone()
        if row is None:
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "LLM_CONFIGURATION_UNAVAILABLE")
        return row

    async def require_active(self, expected: dict[str, Any]) -> None:
        current = await self.active()
        if any(
            current[key] != expected[key]
            for key in ("provider", "selection_version", "version", "enabled", "model_id")
        ):
            raise fail(ErrorCategory.VERSION_INCOMPATIBLE, "LLM_CONFIGURATION_CHANGED")
        if not current["enabled"] or not supported_model(current["provider"], current["model_id"]):
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "PROVIDER_DISABLED_OR_MODEL_UNSELECTED")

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
        if provider in MODELS_BY_PROVIDER and (
            not supported_model(provider, model_id) or model_id != row["model_id"]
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
            value.model_id is not None and not supported_model(provider, value.model_id)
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
            selection = None
            if value.active_llm is not None:
                selection = await (
                    await cx.execute(
                        "SELECT * FROM pii.active_llm_configuration WHERE singleton FOR UPDATE"
                    )
                ).fetchone()
                if selection is None:
                    raise ProductError("UNAVAILABLE")
                if selection["version"] != value.active_llm.expected_version:
                    raise ProductError("CONFLICT")
            # Stable lock ordering also makes overlapping multi-provider batches safe.
            names = {patch.provider for patch in value.updates}
            if value.active_llm is not None:
                names.add(value.active_llm.provider)
            before_rows = {}
            for name in sorted(names):
                before = await (
                    await cx.execute(
                        "SELECT * FROM pii.provider_administration WHERE provider=%s FOR UPDATE",
                        (name,),
                    )
                ).fetchone()
                if before is None:
                    raise ProductError("NOT_FOUND")
                before_rows[name] = before
            if value.active_llm is not None and (
                before_rows[value.active_llm.provider]["version"]
                != value.active_llm.expected_provider_version
            ):
                raise ProductError("CONFLICT")
            for patch in sorted(value.updates, key=lambda item: item.provider):
                before = before_rows[patch.provider]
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
            selected = None
            if selection is not None and value.active_llm is not None:
                after_selection = await (
                    await cx.execute(
                        "UPDATE pii.active_llm_configuration SET provider=%s,version=version+1,"
                        "updated_by=%s,updated_at=clock_timestamp() WHERE singleton RETURNING *",
                        (value.active_llm.provider, principal.user_id),
                    )
                ).fetchone()
                assert after_selection is not None
                selected = self.selection_projection(after_selection)
                await cx.execute(
                    "INSERT INTO pii.operator_provider_control_audit(provider,operation,actor,"
                    "previous_version,next_version,previous_policy,next_policy) "
                    "VALUES(%s,'active_llm',%s,%s,%s,%s,%s)",
                    (
                        after_selection["provider"],
                        principal.user_id,
                        selection["version"],
                        after_selection["version"],
                        Jsonb(self.selection_projection(selection)),
                        Jsonb(selected),
                    ),
                )
        return {"items": changed, **({"active_llm": selected} if selected is not None else {})}
