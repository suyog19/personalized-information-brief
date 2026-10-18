"""Ownership and non-interference controls for Issue 91; no Docker mutations."""

import json
import socket

import pytest

from scripts import local_test_stack as stack
from scripts import test_stack_diagnostics as diagnostics
from scripts.test_stack_probe import guard_dispatch


def manifest():
    m = stack.identity("tester", "a" * 32, 28191)
    m["images"] = {s: "sha256:" + "b" * 64 for s in stack.SERVICES}
    m["resources"] = {"containers": {"runner": "c" * 64}, "volumes": {}, "networks": {}}
    m["state"] = "ready"
    m["engine_id"] = "synthetic-engine"
    m["fingerprint"] = {
        "files": {},
        "commit": "e" * 40,
        "dirty": False,
        "context_sha256": stack.digest(stack.encode({})),
        "patch_sha256": "a" * 64,
    }
    return m


def container(m, service="runner"):
    return {
        "Id": "c" * 64,
        "Image": m["images"][service],
        "Name": "/" + m["project"] + "-" + service,
        "Config": {"Labels": {**stack.labels(m), "com.docker.compose.service": service}},
        "NetworkSettings": {"Networks": {m["project"]: {}}},
        "Mounts": [],
    }


@pytest.mark.parametrize(
    "field,value",
    [
        ("dsn", "postgresql://pii_app@postgres/pii_dev"),
        ("state_dsn", "host=postgres dbname=pii_dev"),
        ("app_id", "pii-runtime"),
        ("port", 8123),
        ("environment", "DEV"),
        ("project", "pii-local-dev"),
        ("owner", "../dev"),
    ],
)
def test_rejects_cross_environment_configuration(field, value):
    m = manifest()
    m[field] = value
    with pytest.raises(stack.Rejected):
        stack.validate_manifest(m)


@pytest.mark.parametrize(
    "mutation", ["foreign_run", "dev_network", "socket", "dev_volume", "service"]
)
def test_rejects_foreign_resources(mutation):
    m = manifest()
    obj = container(m)
    if mutation == "foreign_run":
        obj["Config"]["Labels"][stack.LABEL + ".run"] = "d" * 32
    elif mutation == "dev_network":
        obj["NetworkSettings"]["Networks"]["pii-local-dev"] = {}
    elif mutation == "socket":
        obj["Mounts"] = [{"Type": "bind", "Source": "/var/run/docker.sock"}]
    elif mutation == "dev_volume":
        obj["Mounts"] = [{"Type": "volume", "Name": "pii-local-dev-postgres-data"}]
    else:
        obj["Config"]["Labels"]["com.docker.compose.service"] = "postgres"
    with pytest.raises(stack.Rejected):
        stack.owner_check(m, obj, "container", "runner")


def test_fault_rejects_cross_stack_worker_before_dispatch(monkeypatch, tmp_path):
    m = manifest()
    foreign = manifest()
    foreign.update(stack.identity("other", "d" * 32, 28192))
    monkeypatch.setattr(stack, "inspect", lambda *a: container(foreign))
    calls = []
    monkeypatch.setattr(stack, "docker", lambda *a, **k: calls.append(a))
    with pytest.raises(stack.Rejected):
        stack.fault(tmp_path, m, "runner", "stop")
    assert calls == []


def test_cleanup_prevalidates_all_targets_before_any_mutation(monkeypatch, tmp_path):
    m = manifest()
    m["resources"]["volumes"]["postgres"] = m["project"] + "-postgres"
    monkeypatch.setattr(
        stack,
        "inspect",
        lambda kind, target: (
            container(m)
            if kind == "container"
            else {"Name": m["project"] + "-postgres", "Labels": {stack.LABEL: "v1"}}
        ),
    )
    calls = []
    monkeypatch.setattr(stack, "docker", lambda *a, **k: calls.append(a))
    with pytest.raises(stack.Rejected):
        stack.cleanup(tmp_path, m, True)
    assert calls == []


def test_cleanup_uses_receipt_ids_and_preserves_evidence(monkeypatch, tmp_path):
    m = manifest()
    (tmp_path / "evidence").mkdir()
    witness = tmp_path / "evidence/witness.json"
    witness.write_text("{}")
    monkeypatch.setattr(stack, "inspect", lambda *a: container(m))
    calls = []
    monkeypatch.setattr(stack, "docker", lambda *a, **k: calls.append(a))
    stack.cleanup(tmp_path, m, True)
    assert calls == [("stop", "--time", "15", "c" * 64), ("rm", "c" * 64)]
    assert witness.read_text() == "{}"
    assert json.loads((tmp_path / "manifest.json").read_text())["state"] == "disposed"


def test_cleanup_requires_explicit_state_disposal(tmp_path):
    with pytest.raises(stack.Rejected):
        stack.cleanup(tmp_path, manifest(), False)


def test_manifest_cannot_be_relocated(monkeypatch, tmp_path):
    monkeypatch.setattr(stack, "STORE", tmp_path / "owned")
    path = tmp_path / "foreign.json"
    path.write_text(json.dumps(manifest()))
    with pytest.raises(stack.Rejected):
        stack.owned_path(path)


def test_operator_lock_does_not_remove_another_operators_lock(tmp_path):
    with stack.locked(tmp_path):
        with pytest.raises(FileExistsError):
            with stack.locked(tmp_path):
                pytest.fail("second operator acquired lock")
        assert (tmp_path / "operator.lock").exists()
    assert not (tmp_path / "operator.lock").exists()


def test_live_configuration_not_forwarded(monkeypatch):
    for name in [
        "OPENAI_API_KEY",
        "AWS_PROFILE",
        "PIB_POSTGRES_DSN",
        "COMPOSE_FILE",
        "DOCKER_HOST",
    ]:
        monkeypatch.setenv(name, "deliberately-not-a-real-secret")
    assert not set(stack.child_environment()).intersection(
        {"OPENAI_API_KEY", "AWS_PROFILE", "PIB_POSTGRES_DSN", "COMPOSE_FILE", "DOCKER_HOST"}
    )


def test_phase_observer_is_bounded_and_failure_does_not_mask_outcomes(monkeypatch, tmp_path):
    monkeypatch.setenv("PII_TEST_EVIDENCE", str(tmp_path))
    path = tmp_path / "timings.jsonl"
    diagnostics.event("worker_ready", seconds=0.25)
    assert json.loads(path.read_text())["seconds"] == 0.25
    path.write_text("x" * diagnostics.MAX_BYTES)
    diagnostics.event("worker_ready", seconds=0.5)
    assert path.stat().st_size == diagnostics.MAX_BYTES
    monkeypatch.setenv("PII_TEST_EVIDENCE", str(tmp_path / "missing"))
    diagnostics.event("worker_ready", seconds=0.5)  # Failure is observational only.


def test_template_has_no_shared_control_plane_or_credentials():
    spec = json.loads((stack.ROOT / "compose.test.yaml").read_text())
    assert spec["networks"]["default"]["internal"] is True
    assert set(spec["services"]) == set(stack.SERVICES)
    for name, service in spec["services"].items():
        assert service["container_name"] == "${PROJECT}-" + name
        if name != "gateway":
            assert "networks" not in service  # Only the private default network.
        assert "env_file" not in service
        assert not any("docker.sock" in str(v) for v in service.get("volumes", []))
        assert not any(
            k.startswith(("AWS_", "OPENAI_", "EXA_")) for k in service.get("environment", {})
        )
    assert "ports" not in spec["services"]["runner"]
    assert spec["services"]["gateway"]["ports"] == ["127.0.0.1:${PORT}:8000"]


@pytest.mark.parametrize("field", ["dsn", "app_id", "host"])
def test_dispatch_rejects_other_database_or_control_plane(field):
    m = manifest()
    values = {"dsn": m["dsn"], "app_id": m["app_id"], "host": "sidecar"}
    values[field] = "pii-local-dev"
    with pytest.raises(ValueError):
        guard_dispatch(m, **values)


def test_daemon_change_rejected(monkeypatch):
    m = manifest()
    m["engine_id"] = "owned-local-daemon"
    monkeypatch.setattr(stack, "docker", lambda *a, **k: "another-daemon")
    with pytest.raises(stack.Rejected):
        stack.verify_daemon(m)


def test_desktop_mount_translation_does_not_broaden_allowed_roots():
    assert stack.mount_source("/run/desktop/mnt/host/c/Users/ADMIN/test") == "c:/users/admin/test"
    assert stack.mount_source("/var/run/docker.sock") == "/var/run/docker.sock"
    assert stack.mount_source("/run/desktop/mnt/host/c/pii-local-dev") == "c:/pii-local-dev"


def test_gateway_port_cannot_be_substituted_with_another_stack():
    m = manifest()
    obj = container(m, "gateway")
    obj["NetworkSettings"]["Networks"][m["project"] + "-ingress"] = {}
    obj["HostConfig"] = {
        "PortBindings": {"8000/tcp": [{"HostIp": "127.0.0.1", "HostPort": str(m["port"] + 1)}]}
    }
    with pytest.raises(stack.Rejected):
        stack.owner_check(m, obj, "container", "gateway")


def test_occupied_port_rejected_before_any_docker_operation(monkeypatch):
    for port in range(20000, 60000):
        listener = socket.socket()
        try:
            listener.bind(("127.0.0.1", port))
        except OSError:
            listener.close()
            continue
        break
    else:
        pytest.fail("No admissible TEST port is free")
    with listener:
        listener.listen()
        monkeypatch.setattr(stack, "inspect_context", lambda: pytest.fail("Docker was called"))
        with pytest.raises(OSError):
            stack.create("tester", port)


def test_mutable_image_tags_rejected():
    m = manifest()
    m["images"]["runner"] = "pii-runtime:local-dev"
    with pytest.raises(stack.Rejected):
        stack.validate_manifest(m)


def test_receipt_recovery_cannot_adopt_replaced_container(monkeypatch, tmp_path):
    m = manifest()
    original = m["resources"]["containers"]["runner"]
    replacement = container(m)
    replacement["Id"] = "d" * 64
    monkeypatch.setattr(
        stack,
        "docker",
        lambda *a, **k: "new-id" if a[0] == "container" and a[-1].endswith("-runner$") else "",
    )
    monkeypatch.setattr(stack, "inspect", lambda *a: replacement)
    with pytest.raises(stack.Rejected):
        stack.capture(tmp_path, m)
    assert m["resources"]["containers"]["runner"] == original
    assert not (tmp_path / "manifest.json").exists()
