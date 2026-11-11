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


def test_failure_before_durable_prepare_keeps_verified_legacy_head(tmp_path, monkeypatch):
    async def scenario():
        service, repo, witness, policy = install(tmp_path)

        def interrupted(transition):
            raise PolicyUnavailable("Synthetic failure before durable prepare")

        monkeypatch.setattr(witness, "prepare", interrupted)
        with pytest.raises(PolicyUnavailable):
            await enroll(service, policy)
        assert witness.pending() is None and repo.transitions == {} and repo.state is None
        assert await service.read() is None  # Explicit verified genesis, not an inferred reset.

    asyncio.run(scenario())


def test_lost_ack_after_complete_external_commit_retries_exact_receipt(tmp_path, monkeypatch):
    async def scenario():
        service, repo, witness, policy = install(tmp_path)
        commit = witness.committed

        def lost_ack(transition):
            commit(transition)
            raise PolicyUnavailable("Synthetic lost acknowledgement after complete commit")

        monkeypatch.setattr(witness, "committed", lost_ack)
        with pytest.raises(PolicyUnavailable):
            await enroll(service, policy)
        assert witness.pending() is None and (await service.read()).epoch == 1
        expected = tuple(repo.transitions.values())[0]
        monkeypatch.undo()
        assert await enroll(service, policy) == expected
        assert len(repo.transitions) == len(witness.history()) == 1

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


def test_actual_serving_uid_reads_committed_store_but_cannot_write_it():
    import shutil
    import subprocess
    import sys
    import tempfile
    from pathlib import Path

    async def scenario():
        service, repo, memory, policy = policy_fixture()
        with tempfile.TemporaryDirectory(prefix="pib-source-policy-reader-") as name:
            directory = Path(name)
            os.chown(directory, 0, 10001)
            directory.chmod(0o750)
            witness = FileSourcePolicyWitness(directory, service.authority)
            witness.initialize()
            service.witness = witness
            await enroll(service, policy)
            before = witness.state()
            # The serving UID must not need traversal through the runner owner's
            # private checkout. Copy only public application code, as in the
            # existing populated-handoff UID tests; keep authority permissions strict.
            public_source = directory / "public-source"
            shutil.copytree(
                Path(__file__).resolve().parents[2] / "src",
                public_source,
                ignore=shutil.ignore_patterns("__pycache__"),
            )
            script = """
import json,os,sys
from pathlib import Path
from pib.adapters.source_policy_witness import FileSourcePolicyWitness
from pib.tools.source_policy import SourcePolicyAuthority,PolicyUnavailable
path=Path(sys.argv[1])
witness=FileSourcePolicyWitness(path,SourcePolicyAuthority.model_validate_json(sys.argv[2]))
with witness.guard():
    assert witness.state().epoch == 1
try:
    witness._write('forbidden.json',{})
except PolicyUnavailable:
    pass
else:
    raise AssertionError('Serving UID wrote control authority')
try:
    fd=os.open(path/'head.json',os.O_WRONLY)
except PermissionError:
    pass
else:
    os.close(fd)
    raise AssertionError('Serving UID has filesystem write permission')
"""

            def serving_uid():
                os.setgroups([])
                os.setgid(10001)
                os.setuid(10001)

            result = subprocess.run(
                [
                    str(Path(sys.executable).resolve()),
                    "-c",
                    script,
                    str(directory),
                    service.authority.model_dump_json(),
                ],
                preexec_fn=serving_uid,
                capture_output=True,
                text=True,
                timeout=15,
                cwd=public_source,
                env={
                    "PATH": os.environ["PATH"],
                    "PYTHONPATH": str(public_source),
                    "PYTHONDONTWRITEBYTECODE": "1",
                    "AWS_EC2_METADATA_DISABLED": "true",
                },
            )
            assert result.returncode == 0, result.stderr
            assert witness.state() == before
            assert not (directory / "forbidden.json").exists()

    asyncio.run(scenario())
