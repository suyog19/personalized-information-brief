import asyncio
import json

from pib.adapters.postgres.database import Database
from pib.adapters.postgres.local_restore_authority import LocalRestoreAuthority
from pib.adapters.postgres.restore_fence import PostgresRestoreFence


def test_external_invalidation_fences_existing_process_even_if_db_epoch_matches(
    tmp_path, monkeypatch
):
    path = tmp_path / "authority.json"
    authority = {
        "status": "INITIALIZED",
        "epoch": "operator-initialized",
        "recovery_policy": "INVALIDATE_BEFORE_RESTORE_NO_POPULATED_RESTORE",
    }
    path.write_text(json.dumps(authority))
    calls = []

    async def matching(self):
        calls.append(self.expected_epoch)
        return True

    monkeypatch.setattr(PostgresRestoreFence, "verify", matching)
    fence = LocalRestoreAuthority(Database("postgresql://unused"), authority["epoch"], path)
    assert asyncio.run(fence.verify())
    authority["status"] = "INVALIDATED"
    path.write_text(json.dumps(authority))
    assert not asyncio.run(fence.verify())
    authority["status"] = "INITIALIZED"
    authority["epoch"] = "rotated"
    path.write_text(json.dumps(authority))
    assert not asyncio.run(fence.verify())
    path.write_text("malformed")
    assert not asyncio.run(fence.verify())
    path.unlink()
    assert not asyncio.run(fence.verify())
    assert calls == ["operator-initialized"]
