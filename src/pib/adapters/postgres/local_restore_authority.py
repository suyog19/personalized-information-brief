"""Live independent local invalidation around the existing PostgreSQL fence."""

import json
from pathlib import Path

from pib.adapters.postgres.database import Database
from pib.adapters.postgres.restore_fence import PostgresRestoreFence


class LocalRestoreAuthority(PostgresRestoreFence):
    def __init__(self, database: Database, expected_epoch: str, authority_path: Path):
        super().__init__(database, expected_epoch)
        self.authority_path = authority_path

    async def verify(self) -> bool:
        # Re-read on every admission/revalidation. Invalidation must fence an
        # already-running process, not only the next application startup.
        try:
            authority = json.loads(self.authority_path.read_text(encoding="utf-8"))
            if (
                authority["status"] != "INITIALIZED"
                or authority["epoch"] != self.expected_epoch
                or authority["recovery_policy"] != "INVALIDATE_BEFORE_RESTORE_NO_POPULATED_RESTORE"
            ):
                return False
        except (OSError, ValueError, KeyError, TypeError):
            return False
        return await super().verify()
