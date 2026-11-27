"""Independent-review regressions. All resources and subprocesses are synthetic."""

import copy
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import pytest

from scripts import local_test_stack as stack
from scripts import test_stack_diagnostics as diagnostics
from scripts import test_stack_files as files
from tests.unit.test_local_test_stack import container, manifest


@pytest.mark.parametrize("mutation", ["missing", "short", "name", "network", "volume", "type"])
def test_malformed_receipt_rejected(mutation):
    m = manifest()
    if mutation == "missing":
        del m["resources"]
    elif mutation == "short":
        m["resources"]["containers"]["runner"] = "c" * 12
    elif mutation == "name":
        m["resources"]["containers"]["runner"] = m["project"] + "-runner"
    elif mutation == "network":
        m["resources"]["networks"]["default"] = m["project"]
    elif mutation == "volume":
        m["resources"]["volumes"]["postgres"] = "dev-volume"
    else:
        m["resources"] = []
    with pytest.raises(ValueError):
        stack.validate_manifest(m)


@pytest.mark.parametrize("kind", ["container", "network"])
def test_inspected_id_must_equal_full_receipt(monkeypatch, kind):
    m = manifest()
    obj = container(m)
    if kind == "network":
        m["resources"] = {"containers": {}, "volumes": {}, "networks": {"default": "c" * 64}}
        obj = {"Name": m["project"], "Labels": stack.labels(m)}
    obj["Id"] = "d" * 64
    monkeypatch.setattr(stack, "inspect", lambda *a: obj)
    with pytest.raises(stack.Rejected):
        stack.validate_resources(m)


def test_ingress_collision_rejected_before_build_or_start(monkeypatch, tmp_path):
    m = manifest()
    m.update(state="created", fingerprint={"files": {}})
    (tmp_path / "context").mkdir()
    calls = []

    def docker(*args, **kwargs):
        calls.append(args)
        assert args[0] not in {"build", "compose"}, "mutation reached before collision rejection"
        return "foreign-network" if args[-1].endswith("-ingress$") else ""

    monkeypatch.setattr(stack, "docker", docker)
    with pytest.raises(stack.Rejected):
        stack.up(tmp_path, m)
    assert any(args[-1].endswith("-ingress$") for args in calls)
    assert not (tmp_path / "manifest.json").exists()


def test_linux_mount_paths_preserve_case():
    assert stack.mount_source("/private/Evidence") != stack.mount_source("/private/evidence")


def test_timing_final_bound(monkeypatch, tmp_path):
    monkeypatch.setenv("PII_TEST_EVIDENCE", str(tmp_path))
    path = tmp_path / "timings.jsonl"
    path.write_bytes(b"x" * (diagnostics.MAX_BYTES - 1))
    diagnostics.event("worker_ready", seconds=0.2)
    assert path.stat().st_size <= diagnostics.MAX_BYTES


def test_atomic_manifest_preserves_last_valid_on_interruption(monkeypatch, tmp_path):
    original = manifest()
    stack.save(tmp_path, original)

    def interrupted(*args, **kwargs):
        raise OSError("simulated interruption before atomic replace")

    monkeypatch.setattr(os, "replace", interrupted)
    with pytest.raises(OSError):
        stack.save(tmp_path, {**original, "state": "disposed"})
    assert json.loads((tmp_path / "manifest.json").read_text()) == original


def test_cleanup_interruption_never_guesses_missing_resource(monkeypatch, tmp_path):
    m = manifest()
    (tmp_path / "evidence").mkdir()
    monkeypatch.setattr(stack, "inspect", lambda *a: container(m))
    stack.save(tmp_path, m)
    calls = []
    monkeypatch.setattr(stack, "docker", lambda *a, **k: calls.append(a))
    monkeypatch.setattr(stack, "save", lambda *a: (_ for _ in ()).throw(OSError("interrupted")))
    with pytest.raises(OSError):
        stack.cleanup(tmp_path, copy.deepcopy(m), True)
    assert calls[-1] == ("rm", "c" * 64)
    retained = json.loads((tmp_path / "manifest.json").read_text())
    monkeypatch.setattr(
        stack, "inspect", lambda *a: (_ for _ in ()).throw(stack.Rejected("missing"))
    )
    calls.clear()
    with pytest.raises(stack.Rejected):
        stack.cleanup(tmp_path, retained, True)
    assert calls == []


def test_command_collection_is_bounded():
    with pytest.raises(stack.Rejected):
        stack.command(sys.executable, "-c", "import sys; sys.stdout.write('x'*2000000)")


def test_documented_direct_launcher_entrypoint():
    assert "--manifest" in stack.command(
        sys.executable, "-B", "scripts/local_test_stack.py", "--help"
    )


def volume(m):
    name = m["project"] + "-postgres"
    return {
        "Name": name,
        "Labels": stack.labels(m),
        "CreatedAt": "2026-10-18T01:02:03Z",
        "Driver": "local",
        "Options": None,
        "Scope": "local",
        "Mountpoint": "/var/lib/docker/volumes/" + name + "/_data",
        "Status": None,
    }


@pytest.mark.parametrize(
    "field,value",
    [
        ("CreatedAt", "2026-10-18T01:02:04Z"),
        ("Driver", "foreign"),
        ("Options", {"device": "/dev/sda"}),
        ("Scope", "global"),
        ("Mountpoint", "/foreign"),
        ("Status", {"backing": "foreign"}),
    ],
)
def test_volume_replacement_or_backing_change_rejected(monkeypatch, field, value):
    m = manifest()
    original = volume(m)
    m["resources"] = {
        "containers": {},
        "networks": {},
        "volumes": {"postgres": stack.volume_receipt(original)},
    }
    replacement = {**original, field: value}
    monkeypatch.setattr(stack, "inspect", lambda *a: replacement)
    with pytest.raises(stack.Rejected):
        stack.validate_resources(m)


@pytest.mark.parametrize("operation", ["read", "write", "append"])
@pytest.mark.parametrize("redirect", ["file", "directory", "hardlink"])
def test_redirected_evidence_rejected(tmp_path, operation, redirect):
    victim = tmp_path / "victim"
    victim.write_bytes(b"original")
    evidence = tmp_path / "evidence"
    evidence.mkdir()
    target = evidence / "report.json"
    if redirect == "directory":
        evidence.rmdir()
        foreign = tmp_path / "foreign"
        foreign.mkdir()
        (foreign / "report.json").write_bytes(b"original")
        evidence.symlink_to(foreign, target_is_directory=True)
    elif redirect == "file":
        target.symlink_to(victim)
    else:
        os.link(victim, target)
    with pytest.raises((ValueError, OSError)):
        if operation == "read":
            files.read(target)
        elif operation == "write":
            files.atomic_write(target, b"redirected")
        else:
            files.append_bounded(target, b"redirected", 512000)
    assert victim.read_bytes() == b"original"


@pytest.mark.skipif(os.name == "nt", reason="POSIX descriptor and ACL permissions")
def test_private_permissions_and_redirected_parent(tmp_path):
    tmp_path.chmod(0o777)
    with pytest.raises(stack.Rejected):
        stack.validate_private(tmp_path)
    tmp_path.chmod(0o700)
    stack.validate_private(tmp_path)
    child = tmp_path / "child"
    child.mkdir()
    alias = tmp_path / "alias"
    alias.symlink_to(child, target_is_directory=True)
    with pytest.raises(OSError):
        files.atomic_write(alias / "report", b"no")


def test_timing_parallel_writers_respect_bound(monkeypatch, tmp_path):
    monkeypatch.setenv("PII_TEST_EVIDENCE", str(tmp_path))
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(lambda _: diagnostics.event("worker_ready", seconds=0.2), range(100)))
    data = (tmp_path / "timings.jsonl").read_bytes()
    assert len(data) <= diagnostics.MAX_BYTES
    assert all(json.loads(row)["event"] == "worker_ready" for row in data.splitlines())


def test_witness_timeout_and_unknown_are_persisted(monkeypatch, tmp_path):
    m = manifest()
    monkeypatch.setattr(stack, "validate_resources", lambda m: None)

    def timeout(*a, **kw):
        raise subprocess.TimeoutExpired("synthetic", 1)

    monkeypatch.setattr(stack, "docker", timeout)
    with pytest.raises(subprocess.TimeoutExpired):
        stack.run(tmp_path, m)
    assert json.loads((tmp_path / "manifest.json").read_text())["test_result"] == "TIMEOUT"
    m = manifest()

    def interrupted(*a, **kw):
        raise KeyboardInterrupt()

    monkeypatch.setattr(stack, "docker", interrupted)
    with pytest.raises(KeyboardInterrupt):
        stack.run(tmp_path, m)
    assert json.loads((tmp_path / "manifest.json").read_text())["test_result"] == "UNKNOWN"


def test_automatic_port_selection_succeeds_without_docker(monkeypatch, tmp_path):
    monkeypatch.setattr(stack, "STORE", tmp_path)
    monkeypatch.setattr(stack, "inspect_context", lambda: "unix:///synthetic")
    monkeypatch.setattr(stack, "docker", lambda *a, **kw: "synthetic-engine")
    monkeypatch.setattr(stack, "inspect", lambda *a: {"Id": "sha256:" + "a" * 64})

    def prepare(directory):
        directory.mkdir()
        (directory / "evidence").mkdir()

    monkeypatch.setattr(stack, "prepare_directory", prepare)
    monkeypatch.setattr(stack, "source_context", lambda d: manifest()["fingerprint"])
    path = stack.create("tester", None)
    m = json.loads(files.read(path))
    assert 20000 <= m["port"] <= 59999
    stack.validate_manifest(m)


@pytest.mark.parametrize("outcome", ["timeout", "interrupt", "payload"])
def test_browser_incomplete_and_payload_outputs(monkeypatch, tmp_path, outcome):
    m = manifest()
    names = [
        "pib-app/local-test-stack.config.ts",
        "pib-app/local-stack-tests/boundary.spec.ts",
        "pib-app/package-lock.json",
        "pib-app/local-stack-tests/safe-reporter.cjs",
    ]
    m["fingerprint"]["files"] = {
        name: stack.digest((stack.ROOT / name).read_bytes()) for name in names
    }
    (tmp_path / "evidence").mkdir()
    monkeypatch.setattr(stack, "validate_resources", lambda m: None)

    def execute(*a, **kw):
        if outcome == "timeout":
            raise subprocess.TimeoutExpired("synthetic", 1)
        if outcome == "interrupt":
            raise KeyboardInterrupt()
        return json.dumps({"status": "failed", "errors": ["sensitive-payload"]})

    monkeypatch.setattr(stack, "bounded_command", execute)
    with pytest.raises((subprocess.TimeoutExpired, KeyboardInterrupt, ValueError)):
        stack.browser(tmp_path, m)
    result = json.loads(files.read(tmp_path / "manifest.json"))["browser_result"]
    assert result == {"timeout": "TIMEOUT", "interrupt": "UNKNOWN", "payload": "UNKNOWN"}[outcome]
    assert not (tmp_path / "evidence/browser.json").exists()


@pytest.mark.skipif(os.name == "nt", reason="POSIX ACL check")
def test_foreign_evidence_acl_rejected(monkeypatch, tmp_path):
    monkeypatch.setattr(stack, "command", lambda *a: "user::rwx\ngroup::rwx\nother::---\n")
    with pytest.raises(stack.Rejected):
        stack.validate_evidence(tmp_path)


@pytest.mark.skipif(os.name == "nt", reason="POSIX descriptor-relative rename race")
def test_parent_swap_cannot_redirect_open_descriptor(monkeypatch, tmp_path):
    evidence = tmp_path / "evidence"
    evidence.mkdir()
    foreign = tmp_path / "foreign"
    foreign.mkdir()
    victim = foreign / "report"
    victim.write_bytes(b"original")
    replace = os.replace

    def raced(src, dst, **kw):
        evidence.rename(tmp_path / "pinned")
        evidence.symlink_to(foreign, target_is_directory=True)
        replace(src, dst, **kw)

    monkeypatch.setattr(os, "replace", raced)
    files.atomic_write(evidence / "report", b"safe")
    assert victim.read_bytes() == b"original"
    assert (tmp_path / "pinned/report").read_bytes() == b"safe"


@pytest.mark.skipif(os.name == "nt", reason="POSIX store ownership and FIFO")
def test_shared_store_and_fifo_rejected(tmp_path):
    tmp_path.chmod(0o777)
    with pytest.raises(stack.Rejected):
        stack.validate_store(tmp_path)
    tmp_path.chmod(0o700)
    fifo = tmp_path / "pipe"
    os.mkfifo(fifo)
    with pytest.raises(ValueError):
        files.read(fifo)
