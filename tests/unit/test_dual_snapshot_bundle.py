"""Exact engineering packaging and offline fences, not semantic/model acceptance."""

import asyncio
import json
import socket
from datetime import UTC, datetime, timedelta

import httpx
import pytest

from pib.adapters.research_tools.http import PublicSourceInspector
from pib.adapters.research_tools.snapshots import (
    SNAPSHOT_TOOL,
    SnapshotInspector,
    SnapshotToolProvider,
)
from pib.bootstrap import demo_snapshots
from pib.bootstrap.demo_snapshots import (
    COMPLETE_T0_RELEASE,
    DEFAULT_SNAPSHOT_CHOICE,
    DUAL_CHOICE,
    approved_libraries,
    bundle_digests,
    local_discovery_grant,
    prepare_replay_policy,
    replay_rules,
)
from pib.snapshots import SnapshotLibrary, activate_release
from pib.tools.source_policy import SourcePolicy
from tests.source_policy_support import ADMIN, policy_fixture
from tests.unit.test_snapshot_tools import request


def install_fixture(root):
    libraries = approved_libraries(DUAL_CHOICE)
    (root / "assets").mkdir(parents=True)
    (root / "releases").mkdir()
    for library in libraries:
        for document in library.release.documents:
            (root / f"assets/{document.asset_sha256}.txt").write_bytes(
                library.text(document).encode("utf-8")
            )
        (root / f"releases/{library.digest}.json").write_bytes(
            library.release.model_dump_json().encode("utf-8")
        )
    (root / "active.json").write_text(json.dumps({"release_sha256": libraries[0].digest}))
    return libraries


def test_exact_pair_unique_assets_and_default_unchanged(tmp_path):
    initial, later = install_fixture(tmp_path)
    assert DEFAULT_SNAPSHOT_CHOICE == "t0-v2"
    assert (initial.digest, later.digest) == bundle_digests(DUAL_CHOICE)
    assert len(list((tmp_path / "assets").iterdir())) == 19
    assert len(list((tmp_path / "releases").iterdir())) == 2
    assert SnapshotLibrary.active(tmp_path).digest == COMPLETE_T0_RELEASE
    assert all(d in later.release.documents for d in initial.release.documents)


def test_37_rules_prepared_with_independent_witness_and_not_retained_repair():
    async def exercise():
        service, repo, witness, _ = policy_fixture()
        from pib.runtime.policy import fingerprint

        service.authority = service.authority.model_copy(
            update={"baseline_digest": fingerprint([])}
        )
        witness.authority = service.authority
        await service.change(
            ADMIN,
            kind="ENROLL",
            expected_epoch=0,
            idempotency_key="empty-demo",
            reason="Synthetic empty installation",
            policy=SourcePolicy(policy_id="demo", revision=1),
        )
        initial, later = approved_libraries(DUAL_CHOICE)
        deadline = datetime.now(UTC) + timedelta(days=1)
        await prepare_replay_policy(service, ADMIN, initial, deadline, additional=(later,))
        state = await service.read()
        assert state == witness.state() == repo.state
        assert state.epoch == 2 and len(state.policy.rules) == 37
        assert len({r.version.grant.rights_ref for r in state.policy.rules}) == 37
        assert all(r.version.grant.path_exact for r in state.policy.rules)
        assert all(r.version.grant.expires_at == deadline for r in state.policy.rules)
        assert "engineering-only" in witness.history()[-1].approval_ref
        with pytest.raises(ValueError, match="empty baseline"):
            await prepare_replay_policy(service, ADMIN, initial, deadline, additional=(later,))

    asyncio.run(exercise())


@pytest.mark.parametrize("damage", ["asset", "manifest", "missing"])
def test_candidate_corruption_fails_before_policy(tmp_path, monkeypatch, damage):
    import shutil

    source = demo_snapshots.BUNDLED_LIBRARY
    target = tmp_path / "bundled"
    shutil.copytree(source / "t0", target / "t0")
    shutil.copytree(source / "issue-189-staging-v0.1", target / "issue-189-staging-v0.1")
    candidate = target / "issue-189-staging-v0.1"
    if damage == "manifest":
        (candidate / "proposal/release-proposal.json").write_text('{"documents":[]}')
    else:
        asset = (
            candidate
            / "assets/1194a49414199411d74b66bf7f08cfd11e335fa429e602f4776ba80c24dc9034.txt"
        )
        if damage == "missing":
            asset.unlink()
        else:
            asset.write_text("altered")
    monkeypatch.setattr(demo_snapshots, "BUNDLED_LIBRARY", target)
    with pytest.raises((ValueError, OSError)):
        approved_libraries(DUAL_CHOICE)


@pytest.mark.parametrize("denial", ["revoked", "expired"])
def test_all_grants_do_not_expose_future_release_or_internet(tmp_path, monkeypatch, denial):
    initial, later = install_fixture(tmp_path)
    deadline = datetime.now(UTC) + timedelta(days=1)
    rights = {
        "current": tuple(
            r.version.grant for lib in (initial, later) for r in replay_rules(lib, deadline)
        )
    }

    def forbidden(*args, **kwargs):
        pytest.fail("Snapshot attempted Internet/provider access")

    monkeypatch.setattr(socket, "getaddrinfo", forbidden)
    monkeypatch.setattr(httpx.AsyncClient, "send", forbidden)
    candidate = next(d for d in later.release.documents if d not in initial.release.documents)

    def provider(digest):
        library = SnapshotLibrary(tmp_path, digest)
        return SnapshotToolProvider(
            SnapshotInspector(library, PublicSourceInspector(lambda: rights["current"])),
            lambda: local_discovery_grant(deadline),
            environment="TEST",
        )

    async def exercise():
        r0 = provider(initial.digest)
        result = await r0.execute(request(SNAPSHOT_TOOL, {"query": "SWE rebench"}))
        assert all(candidate.version_id not in c["url"] for c in result.content["candidates"])
        for url in (
            candidate.provenance(later.digest).locator,
            str(candidate.original_url),
            candidate.provenance(initial.digest).locator,
            "https://example.com/unrelated",
        ):
            denied = await r0.execute(request("research.inspect", {"url": url}))
            assert denied.content["status"] in {"DENIED", "INVALID"}
        assert (await r0.execute(request("research.search", {"query": "SWE"}))).content[
            "status"
        ] == "DENIED"
        activate_release(tmp_path, later.digest, initial.digest)
        delta = provider(later.digest)
        for doc in later.release.documents:
            result = await delta.execute(
                request(
                    "research.inspect",
                    {
                        "url": doc.provenance(later.digest).locator,
                    },
                )
            )
            assert result.content["status"] == "OK"
        # Old provider remains pinned, including direct alias resolution, after selection.
        assert (
            await r0.execute(
                request(
                    "research.inspect",
                    {
                        "url": str(candidate.original_url),
                    },
                )
            )
        ).content["status"] == "DENIED"
        rights["current"] = (
            ()
            if denial == "revoked"
            else tuple(
                grant.model_copy(update={"expires_at": datetime.now(UTC) - timedelta(seconds=1)})
                for grant in rights["current"]
            )
        )
        assert (
            await delta.execute(
                request(
                    "research.inspect",
                    {
                        "url": candidate.provenance(later.digest).locator,
                    },
                )
            )
        ).content["status"] == "DENIED"

    asyncio.run(exercise())


def test_cas_crash_marker_wrong_expected_and_history(tmp_path, monkeypatch):
    from pib import snapshots

    initial, later = install_fixture(tmp_path)
    history = SnapshotLibrary(tmp_path, initial.digest)
    with pytest.raises(ValueError, match="changed"):
        activate_release(tmp_path, later.digest, "0" * 64)
    original = snapshots.os.replace
    monkeypatch.setattr(snapshots.os, "replace", lambda *a: (_ for _ in ()).throw(OSError("crash")))
    with pytest.raises(OSError, match="crash"):
        activate_release(tmp_path, later.digest, initial.digest)
    monkeypatch.setattr(snapshots.os, "replace", original)
    assert (tmp_path / "active.pending").exists()
    for digest in (initial.digest, later.digest):
        with pytest.raises(ValueError, match="Interrupted"):
            activate_release(tmp_path, digest, initial.digest)
    with pytest.raises(ValueError, match="Interrupted"):
        SnapshotLibrary.active(tmp_path)
    history.validate()  # Explicit historical bindings do not consult or rewrite the selector.
