"""Current, uncached settings and atomic versioned administrator updates."""

from typing import Any

from psycopg import AsyncConnection
from psycopg.types.json import Jsonb

from pib.adapters.postgres.database import Database
from pib.application.capabilities import FLAGS, CapabilityPatch, CapabilitySettings
from pib.application.models import ProductError
from pib.application.provider_administration import is_admin
from pib.identity.models import Principal


class PostgresCapabilities:
    def __init__(self, database: Database) -> None:
        self.database = database

    @staticmethod
    def settings(row: dict[str, Any] | None) -> CapabilitySettings:
        if row is None:
            raise ProductError("UNAVAILABLE")
        return CapabilitySettings.model_validate({key: row[key] for key in (*FLAGS, "version")})

    @classmethod
    async def in_transaction(
        cls, cx: AsyncConnection[dict[str, Any]], *, fence: bool = False
    ) -> CapabilitySettings:
        row = await (
            await cx.execute(
                "SELECT * FROM pii.admin_capabilities" + (" FOR SHARE" if fence else "")
            )
        ).fetchone()
        return cls.settings(row)

    async def current(self) -> CapabilitySettings:
        async with self.database.transaction() as cx:
            return await self.in_transaction(cx)

    async def read(self, principal: Principal) -> CapabilitySettings:
        if not is_admin(principal):
            raise ProductError("NOT_FOUND")
        return await self.current()

    async def update(self, principal: Principal, patch: CapabilityPatch) -> CapabilitySettings:
        if not is_admin(principal):
            raise ProductError("NOT_FOUND")
        patch = CapabilityPatch.model_validate(patch.model_dump(exclude_unset=True))
        edits = patch.model_dump(exclude_unset=True, exclude={"expected_version"})
        async with self.database.transaction() as cx:
            row = await (
                await cx.execute("SELECT * FROM pii.admin_capabilities FOR UPDATE")
            ).fetchone()
            before = self.settings(row)
            if before.version != patch.expected_version:
                raise ProductError("CONFLICT")
            values = before.model_dump() | edits | {"version": before.version + 1}
            after = CapabilitySettings.model_validate(values)
            # Identifiers come exclusively from the closed, constant flag list.
            await cx.execute(
                "UPDATE pii.admin_capabilities SET "
                + ",".join(name + "=%s" for name in FLAGS)
                + ",version=%s,updated_by=%s,updated_at=clock_timestamp() WHERE singleton",
                (*[getattr(after, name) for name in FLAGS], after.version, principal.user_id),
            )
            await cx.execute(
                "INSERT INTO pii.admin_capability_audit"
                "(version,actor,tenant_id,previous_settings,next_settings) VALUES(%s,%s,%s,%s,%s)",
                (
                    after.version,
                    principal.user_id,
                    principal.tenant_id,
                    Jsonb(before.model_dump()),
                    Jsonb(after.model_dump()),
                ),
            )
        return after
