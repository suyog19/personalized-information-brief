"""Serving gate bound to an externally managed restore epoch.

The deployment must rotate the external epoch on restore, reconcile deletion
barriers from its independent ledger, then install the new epoch in PostgreSQL.
This gate cannot certify infrastructure that has not implemented that procedure.
"""

from pib.adapters.postgres.database import Database
from pib.core.errors import PortError


class PostgresRestoreFence:
    def __init__(self, database: Database, expected_epoch: str) -> None:
        if not expected_epoch.strip():
            raise ValueError("An external restore epoch is required")
        self.database = database
        self.expected_epoch = expected_epoch

    async def verify(self) -> bool:
        try:
            async with self.database.transaction() as cx:
                row = await (
                    await cx.execute(
                        "SELECT epoch FROM pii.knowledge_restore_gate WHERE singleton=true",
                    )
                ).fetchone()
                return row is not None and row["epoch"] == self.expected_epoch
        except PortError:
            return False
