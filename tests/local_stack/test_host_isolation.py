"""Opt-in host witnesses against two independently owned synthetic TEST stacks."""

import copy
import json
import os
from pathlib import Path

import pytest

from scripts import local_test_stack as stack
from scripts.test_stack_probe import guard_dispatch

pytestmark = pytest.mark.skipif(
    not os.environ.get("PII_TEST_FIRST_MANIFEST") or not os.environ.get("PII_TEST_SECOND_MANIFEST"),
    reason="two explicitly selected owned TEST stacks required",
)


def pair():
    first = stack.owned_path(Path(os.environ["PII_TEST_FIRST_MANIFEST"]))
    second = stack.owned_path(Path(os.environ["PII_TEST_SECOND_MANIFEST"]))
    assert first[1]["project"] != second[1]["project"]
    for _, manifest in (first, second):
        stack.verify_daemon(manifest)
        stack.validate_resources(manifest)
    return first, second


def test_cross_stack_dispatch_fault_cleanup_and_port_rejected():
    (_, peer), (directory, current) = pair()
    original_peer = {
        name: stack.inspect("container", target)["State"]["StartedAt"]
        for name, target in peer["resources"]["containers"].items()
    }
    changed = copy.deepcopy(current)
    changed["dsn"] = peer["dsn"]
    with pytest.raises(ValueError):
        stack.validate_manifest(changed)
    with pytest.raises(ValueError):
        guard_dispatch(current, current["dsn"], peer["app_id"], "sidecar")
    changed = copy.deepcopy(current)
    changed["resources"]["containers"]["runner"] = peer["resources"]["containers"]["runner"]
    with pytest.raises(ValueError):
        stack.fault(directory, changed, "runner", "stop")
    changed = copy.deepcopy(current)
    changed["resources"]["volumes"]["postgres"] = peer["resources"]["volumes"]["postgres"]
    with pytest.raises(ValueError):
        stack.cleanup(directory, changed, True)
    with pytest.raises(OSError):
        stack.create("collision", current["port"])
    assert original_peer == {
        name: stack.inspect("container", target)["State"]["StartedAt"]
        for name, target in peer["resources"]["containers"].items()
    }


def test_private_database_network_and_runtime_fingerprints():
    (peer_directory, peer), (directory, current) = pair()
    foreign = stack.inspect("container", peer["resources"]["containers"]["postgres"])
    address = foreign["NetworkSettings"]["Networks"][peer["project"]]["IPAddress"]
    probe = (
        "import socket; s=socket.socket(); s.settimeout(1); "
        f"print(s.connect_ex(({address!r},5432)) != 0)"
    )
    assert (
        stack.docker(
            "exec", current["resources"]["containers"]["runner"], "python", "-c", probe
        ).strip()
        == "True"
    )
    for d, m in ((peer_directory, peer), (directory, current)):
        stack.verify_runtime(d, m)
        assert json.loads((d / "evidence/installed-source.json").read_text())["matches_context"]
