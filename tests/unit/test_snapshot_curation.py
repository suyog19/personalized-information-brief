"""Deterministic offline CLI integrity and existing source-witness provisioning."""

import asyncio
from datetime import UTC, datetime, timedelta

import pytest

from pib.adapters.research_tools.http import PublicSourceInspector
from pib.adapters.research_tools.snapshots import SnapshotInspector
from pib.application.source_policy import SourcePolicyAccess
from pib.bootstrap.demo_snapshots import approved_library, pilot_library, prepare_replay_policy
from pib.runtime.policy import fingerprint
from pib.snapshots import SnapshotLibrary
from pib.tools.source_policy import SourcePolicy
from scripts.pib_snapshot import main
from tests.source_policy_support import ADMIN, policy_fixture


def test_cli_draft_crud_freeze_validate_activate_and_immutable_update(tmp_path):
    library = pilot_library()
    document = library.release.documents[0]
    metadata = tmp_path / "metadata.json"
    metadata.write_text(document.model_dump_json(), encoding="utf-8")
    content = tmp_path / "source.txt"
    content.write_text(library.text(document), encoding="utf-8", newline="\n")
    root = tmp_path / "library"

    def command(*args):
        return main(["--root", str(root), *args])

    assert command("create", "--metadata", str(metadata), "--content", str(content)) == 0
    assert command("read", "--id", document.version_id) == 0
    assert command("list", "--query", "Cedar") == 0
    assert command("update", "--metadata", str(metadata)) == 0
    assert command("freeze", "--ids", document.version_id) == 0
    release = next((root / "releases").glob("*.json")).stem
    assert command("validate", "--release", release) == 0
    assert command("activate-release", "--release", release) == 0
    assert SnapshotLibrary.active(root).digest == release
    before = (root / "releases" / f"{release}.json").read_bytes()
    assert command("update", "--metadata", str(metadata)) == 1
    assert command("delete", "--id", document.version_id) == 0
    assert command("freeze", "--ids", document.version_id) == 1
    assert (root / "releases" / f"{release}.json").read_bytes() == before
    assert command("validate", "--release", release) == 0
    (root / "active.pending").write_text("interrupted")
    assert command("validate") == 1


@pytest.mark.parametrize("choice,count", [("pilot-v1", 3), ("t0-v1", 11), ("t0-v2", 18)])
def test_automatic_preapproved_replay_uses_existing_enrollment_activation_and_witness(
    choice, count
):
    async def exercise():
        service, repo, witness, _ = policy_fixture()
        # Same unchanged empty-baseline contract as a fresh Academic Demo.
        authority = service.authority.model_copy(update={"baseline_digest": fingerprint([])})
        service.authority = witness.authority = authority
        await service.change(
            ADMIN,
            kind="ENROLL",
            expected_epoch=0,
            idempotency_key="empty-demo",
            policy=SourcePolicy(policy_id="demo", revision=1),
            reason="Fixture empty academic setup",
            approval_ref="fixture",
        )
        library = approved_library(choice)
        deadline = datetime.now(UTC) + timedelta(days=1)
        await prepare_replay_policy(service, ADMIN, library, deadline)
        state = await service.read()
        assert state.epoch == 2 and len(state.policy.rules) == count
        assert witness.head == repo.state and witness.pending() is None
        access = SourcePolicyAccess(service)
        await access.verify()
        inspector = SnapshotInspector(
            library, PublicSourceInspector(lambda: (), source_policy=access)
        )
        locator = library.release.documents[0].provenance(library.digest).locator
        admitted = await inspector.access_for(locator)
        assert {p.basis for p in admitted.permissions} == {"SOURCE_RIGHTS"}
        with pytest.raises(ValueError, match="newly enrolled"):
            await prepare_replay_policy(service, ADMIN, library, deadline)

    asyncio.run(exercise())
