"""Actual protected control files and failure boundaries on an isolated POSIX host."""

import asyncio
import json
import os

import pytest

from pib.adapters.source_policy_witness import FileSourcePolicyWitness
from pib.tools.source_policy import PolicyUnavailable
from tests.source_policy_support import ADMIN, enroll, policy_fixture

pytestmark = pytest.mark.skipif(
    os.name != "posix" or getattr(os, "geteuid", lambda: -1)() != 0,
    reason="actual isolated POSIX operator permissions required",
)


def install(tmp_path):
    service, repo, memory, policy = policy_fixture()
    directory = tmp_path / "control"
    directory.mkdir(mode=0o750)
    witness = FileSourcePolicyWitness(directory, service.authority)
    witness.initialize()
    service.witness = witness
    return service, repo, witness, policy


@pytest.mark.parametrize("failure", ["before_db", "after_db", "after_head"])
def test_actual_durable_pending_survives_crash_boundaries(tmp_path, monkeypatch, failure):
    async def scenario():
        service, repo, witness, policy = install(tmp_path)
        if failure == "before_db":
            repo.fail = True
        elif failure == "after_db":
            monkeypatch.setattr(
                witness,
                "committed",
                lambda t: (_ for _ in ()).throw(PolicyUnavailable("Synthetic crash")),
            )
        else:
            write = witness._write

            def after_head(name, value, **kw):
                write(name, value, **kw)
                if name == "head.json":
                    raise PolicyUnavailable("Synthetic crash after durable head")

            monkeypatch.setattr(witness, "_write", after_head)
        with pytest.raises(PolicyUnavailable):
            await enroll(service, policy)
        assert witness.pending() is not None
        with pytest.raises(PolicyUnavailable):
            await service.read()
        repo.fail = False
        monkeypatch.undo()
        await service.reconcile(ADMIN)
        assert (await service.read()).epoch == 1
        assert witness.pending() is None and len(repo.transitions) == 1
        with pytest.raises(PolicyUnavailable):
            witness.initialize()

    asyncio.run(scenario())


@pytest.mark.parametrize(
    "damage", ["missing_head", "wrong_store", "corrupt_archive", "unsafe_permissions", "symlink"]
)
def test_missing_or_corrupt_authority_never_becomes_legacy(tmp_path, damage):
    async def scenario():
        service, repo, witness, policy = install(tmp_path)
        await enroll(service, policy)
        if damage == "missing_head":
            (witness.directory / "head.json").unlink()
        elif damage == "wrong_store":
            path = witness.directory / "descriptor.json"
            data = json.loads(path.read_text())
            data["witness_store_id"] = "wrong"
            path.write_text(json.dumps(data))
        elif damage == "corrupt_archive":
            from pib.runtime.policy import fingerprint

            path = witness.directory / (
                "grant-" + fingerprint(policy.rules[0].version.grant.rights_ref) + ".json"
            )
            data = json.loads(path.read_text())
            data["body"]["grant"]["allow_display"] = False
            path.write_text(json.dumps(data))
            with pytest.raises(PolicyUnavailable):
                witness.archived(policy.rules[0].version.grant.rights_ref)
            return
        elif damage == "unsafe_permissions":
            (witness.directory / "head.json").chmod(0o666)
        else:
            path = witness.directory / "head.json"
            target = tmp_path / "old-head"
            path.rename(target)
            path.symlink_to(target)
        with pytest.raises(PolicyUnavailable):
            await service.read()
        assert repo.state.revoked == ()

    asyncio.run(scenario())


def test_root_owned_leaf_under_replaceable_parent_is_not_authority(tmp_path):
    service, repo, witness, policy = install(tmp_path)
    tmp_path.chmod(0o777)
    try:
        with pytest.raises(PolicyUnavailable, match="ancestry"):
            with witness.guard():
                witness.state()
    finally:
        tmp_path.chmod(0o700)
