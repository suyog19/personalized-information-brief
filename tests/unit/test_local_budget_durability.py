"""Reservation persistence failures must stop before any external dispatch."""

import asyncio
import json
import os
import stat

import pytest

from pib.adapters.model.local_acceptance_budget import LocalAcceptanceBudget
from pib.adapters.model.local_knowledge_privacy import PrivacyDecision
from pib.model.models import ModelRequest

pytestmark = pytest.mark.skipif(os.name != "posix", reason="Linux cloud durability")


@pytest.mark.parametrize("failed_sync", ["file", "directory"])
def test_failed_reservation_sync_never_dispatches_and_retains_state(
    monkeypatch, tmp_path, failed_sync
):
    path = tmp_path / "budget.json"
    opening = {
        "approval_ref": "unpaid",
        "max_calls": 2,
        "max_usd": 1,
        "single_attempt_per_operation": True,
        "calls": [],
    }
    path.write_text(json.dumps(opening))
    path.chmod(0o600)
    request = ModelRequest(
        operation_ref="unpaid-operation",
        instructions="unit",
        input_json="{}",
        prompt_version="unit",
        output_schema_version="unit",
        max_output_tokens=100,
    )

    class Provider:
        async def generate(self, *args):
            pytest.fail("persistence failure must prevent paid dispatch")

    fsync = os.fsync

    def failing_sync(descriptor):
        kind = "directory" if stat.S_ISDIR(os.fstat(descriptor).st_mode) else "file"
        if kind == failed_sync:
            raise OSError("injected persistence failure")
        return fsync(descriptor)

    monkeypatch.setattr(os, "fsync", failing_sync)
    with pytest.raises(OSError, match="persistence failure"):
        asyncio.run(
            LocalAcceptanceBudget(Provider(), path, 0.000002, 0.000010).generate(
                request, PrivacyDecision
            )
        )
    retained = json.loads(path.read_text())
    if failed_sync == "file":
        assert retained == opening
        pending = list(tmp_path.glob(".budget.json-*.pending"))
        assert len(pending) == 1 and pending[0].stat().st_mode & 0o777 == 0o600
        assert json.loads(pending[0].read_text())["calls"][0]["status"] == "STARTED"
    else:
        assert retained["calls"][0]["status"] == "STARTED"
        assert retained["calls"][0]["charged_usd"] > 0


def test_stale_pending_symlink_is_not_followed(tmp_path):
    protected = tmp_path / "other-record"
    protected.write_text("retained")
    ledger = tmp_path / "budget.json"
    ledger.with_suffix(".pending").symlink_to(protected)
    LocalAcceptanceBudget(None, ledger, 0.000002, 0.000010)._save({"calls": []})
    assert protected.read_text() == "retained"
    assert ledger.with_suffix(".pending").is_symlink()
    assert json.loads(ledger.read_text()) == {"calls": []}
