"""Append-only metadata witnesses; never receives a credential or derived digest."""

from pib.adapters.postgres.database import Database


class PostgresCredentialAudit:
    def __init__(self, database: Database) -> None:
        self.database = database

    async def record(
        self, operation_id: str, provider: str, actor: str, action: str, phase: str, revision: str
    ) -> None:
        async with self.database.transaction() as cx:
            await cx.execute(
                "INSERT INTO pii.provider_credential_audit "
                "(operation_id,provider,actor,action,phase,revision) VALUES(%s,%s,%s,%s,%s,%s)",
                (operation_id, provider, actor, action, phase, revision),
            )
