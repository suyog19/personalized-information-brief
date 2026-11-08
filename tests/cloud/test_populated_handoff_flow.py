"""Fault injection for operational ordering; actual PostgreSQL/process tests are separate.

Docker/DB routing is simulated here; journal writes and protected files are real.
These tests do not substitute for the real fence/provider/process integration suite.
"""

import copy
import importlib.util
import json
import os
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

pytestmark = pytest.mark.skipif(os.name != "posix", reason="Linux durable operator filesystem")
OLD, NEW = "1" * 40, "2" * 40


def load():
    path = Path(__file__).resolve().parents[2] / "infra/cloud/pib-dev/populated_handoff.py"
    spec = importlib.util.spec_from_file_location("populated_handoff_flow", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(path.parent))
    try:
        spec.loader.exec_module(module)
    finally:
        sys.path.pop(0)
    return module


def release(tag):
    return {
        "source_tag": tag,
        "filesystem_uuid": "test-only",
        "configuration": {"same-config": "a" * 64},
        "migrations": {"same-schema": "b" * 64},
        "live_authority_sha256": "c" * 64,
        "images": {
            "runtime": "runtime:" + tag,
            "admin-edge": "admin:" + tag,
            **dict.fromkeys(
                ("consumer-edge", "dapr-placement", "dapr-scheduler", "dapr-sidecar"), "retained"
            ),
        },
    }


@pytest.fixture
def flow(tmp_path, monkeypatch):
    module = load()
    events = []
    state = SimpleNamespace(
        role=None,
        frozen=False,
        file_locked=False,
        file_mode=0o700,
        running=True,
        tag=OLD,
        edges=set(("consumer-edge", "operator-edge")),
        active=0,
        fault=None,
        retarget=False,
        database={"immutable-history": "full-row-digest", "held-usd": "0.255726"},
    )
    original_mode = {"mode": 0o700, "uid": 10001, "gid": 10001, "lock_dev": 1, "lock_ino": 2}
    for name in (
        "provider-key",
        "provider-credentials",
        "knowledge-authority",
        "acceptance",
        "research",
    ):
        (tmp_path / name).mkdir()
    (tmp_path / "acceptance/model-ledger.json").write_text(json.dumps({"calls": []}))
    (tmp_path / "acceptance/model-ledger.dispatch.lock").write_text("0")
    (tmp_path / "deployment.env").write_text("retained-test-configuration")
    (tmp_path / "release.json").write_text(json.dumps(release(OLD)))

    class Session:
        def __enter__(self):
            return self

        def __exit__(self, *_):
            self.close()

        def close(self):
            state.frozen = False

        def query(self, sql):
            assert sql.startswith("ALTER ROLE pii_app IN DATABASE pii_dev")
            state.role = "on"
            events.append("db:new-connections-read-only")

    class Fence:
        def __init__(self, session, control):
            self.session = session

        def role_setting(self):
            return state.role

        def freeze(self):
            state.frozen = True
            events.append("db:freeze")

        def release(self):
            state.frozen = False

        def work_counts(self):
            return {
                **dict.fromkeys(
                    (
                        "runs",
                        "operations",
                        "outbox",
                        "interactions",
                        "presentations",
                        "schedules",
                        "occurrences",
                        "conversations",
                        "learning",
                        "feedback",
                        "advisory",
                        "prepared",
                    ),
                    0,
                ),
                "runs": state.active,
            }

        def snapshot(self):
            events.append("db:witness")
            return copy.deepcopy(state.database)

        def install(self):
            assert state.frozen
            assert state.active == 0
            state.role = "on"
            events.append("db:install")
            if state.fault == "after-db-fence":
                state.fault = None
                raise ValueError("synthetic operator loss after DB fence")

        def restore(self, setting):
            assert not state.running
            events.append("db:restore")
            state.role = setting

    class FileFence:
        def __init__(self, root):
            assert root == tmp_path

        def metadata(self):
            return {**original_mode, "mode": state.file_mode}

        def acquire(self, timeout=120):
            state.file_locked = True
            events.append("file:lock")

        def install(self, original):
            assert state.file_locked
            assert original == original_mode
            state.file_mode = 0o500
            events.append("file:install")
            if state.fault == "after-file-fence":
                state.fault = None
                raise ValueError("synthetic operator loss after file fence")

        def verify(self, original):
            assert original == original_mode
            if state.file_mode != 0o500:
                raise ValueError("Missing persistent file fence")

        def restore(self, original):
            assert not state.running
            self.verify(original)
            state.file_mode = original["mode"]
            events.append("file:restore")

        def close(self):
            state.file_locked = False

    class Operator:
        def preflight(self, *_):
            pass

        def verify_metadata_policy(self, **_):
            pass

        def verify_workload_model(self, *_):
            pass

        def live_authority_digest(self, *_):
            return "c" * 64

        def release_identity(self, tag, *_, **__):
            value = release(tag)
            del value["live_authority_sha256"]
            if state.retarget and tag == NEW:
                value["images"]["runtime"] = "retargeted-image"
            return value

        def verify_release(self, root, tag, *_, **__):
            assert json.loads((root / "release.json").read_text()) == release(tag)

        def compose(self, *args, env):
            if args[:2] == ("ps", "-q"):
                return args[2] + "-id"
            assert args[:6] == ("up", "-d", "--no-deps", "--wait", "--wait-timeout", "120")
            for service in args[6:]:
                events.append("start:" + service + ":" + env["PIB_DEV_IMAGE_TAG"])
                if service == "pib-runtime":
                    state.running, state.tag = True, env["PIB_DEV_IMAGE_TAG"]
                else:
                    state.edges.add(service)
            return ""

        def execute(self, command):
            assert command[:3] == ["docker", "update", "--restart=unless-stopped"]
            return ""

    def graceful(operator, service, env, timeout=120):
        events.append("drain:" + service)
        if service == "pib-runtime":
            state.running = False
        else:
            state.edges.discard(service)

    def candidate(operator, tag, env, expected_image, read_only):
        assert expected_image == release(tag)["images"]["runtime"]
        assert state.running and state.tag == tag
        assert (state.role == "on") == read_only
        events.append("verify:" + tag + (":ro" if read_only else ":rw"))
        if state.fault == "candidate-health" and tag == NEW and read_only:
            raise ValueError("synthetic candidate health failure")
        if state.fault == "accepted-health" and tag == NEW and not read_only:
            state.active = 1  # Already accepted work must not be force-stopped.
            raise ValueError("synthetic failure after accepted activation")

    real_durable = module.durable

    def journal(path, value):
        real_durable(path, value)
        phase = value.get("phase", "release")
        events.append("journal:" + phase)
        if phase == "DRAINED" and state.fault == "retarget-before-start":
            state.retarget = True

    monkeypatch.setattr(module, "sessions", lambda _: Session())
    monkeypatch.setattr(module, "DatabaseFence", Fence)
    monkeypatch.setattr(module, "FileFence", FileFence)
    monkeypatch.setattr(module, "graceful", graceful)
    monkeypatch.setattr(module, "verify_candidate", candidate)
    monkeypatch.setattr(module, "verify_edge", lambda *_: events.append("verify:admin-image"))
    monkeypatch.setattr(
        module, "stable_services", lambda _: {"unchanged-stateful-services": "same-id"}
    )
    monkeypatch.setattr(module, "verify_sources", lambda _: "d" * 64)
    monkeypatch.setattr(module, "terminal_obligations", lambda _: None)
    monkeypatch.setattr(module, "durable", journal)
    args = SimpleNamespace(
        root=tmp_path,
        command="prepare-populated",
        previous_tag=OLD,
        tag=NEW,
        filesystem_uuid="test-only",
        installation="test-only",
        drain_seconds=0,
        workload=True,
        private_auth=True,
        live=True,
        public=True,
        acceptance_ref=None,
    )
    return SimpleNamespace(
        module=module,
        state=state,
        events=events,
        operator=Operator(),
        args=args,
        root=tmp_path,
        env={"PIB_DEV_IMAGE_TAG": NEW},
    )


def execute(flow):
    flow.module.run(flow.operator, flow.args, flow.env)


def receipt(flow):
    return json.loads((flow.root / "populated-handoff.json").read_text())


def test_prepare_preserves_witness_and_leaves_both_fences_and_ingress_closed(flow):
    original_database = copy.deepcopy(flow.state.database)
    execute(flow)
    value = receipt(flow)
    assert value["phase"] == "CANDIDATE_ACCEPTED_READ_ONLY"
    assert value["database"] == original_database == flow.state.database
    assert json.loads((flow.root / "release.json").read_text()) == release(OLD)
    assert flow.state.role == "on" and flow.state.file_mode == 0o500
    assert flow.state.edges == set()
    assert flow.events.index("db:witness") < flow.events.index("file:install")
    assert flow.events.index("file:install") < flow.events.index("db:install")
    assert flow.events.index("journal:FENCED") < flow.events.index("drain:pib-runtime")


def test_active_work_refuses_before_persistent_fence_and_keeps_old_backend_alive(flow):
    flow.state.active = 1
    with pytest.raises(ValueError, match="Drain/freeze incomplete"):
        execute(flow)
    assert flow.state.running and flow.state.tag == OLD
    assert flow.state.role is None and flow.state.file_mode == 0o700
    assert "db:install" not in flow.events
    assert receipt(flow)["phase"] == "PREPARING"


def test_candidate_failure_rolls_back_only_application_without_reverting_history(flow):
    flow.state.fault = "candidate-health"
    with pytest.raises(ValueError, match="candidate health"):
        execute(flow)
    original = copy.deepcopy(flow.state.database)
    assert flow.state.role == "on" and flow.state.file_mode == 0o500
    assert flow.state.edges == set()
    flow.state.fault = None
    flow.args.command = "rollback-populated"
    execute(flow)
    assert receipt(flow)["phase"] == "PREVIOUS_ACCEPTED_READ_ONLY"
    assert flow.state.tag == OLD and flow.state.running
    assert flow.state.database == original
    assert flow.state.role == "on" and flow.state.edges == set()
    assert json.loads((flow.root / "release.json").read_text()) == release(OLD)


def test_accept_reopens_only_after_read_only_acceptance_and_stopped_backend(flow):
    execute(flow)
    before = copy.deepcopy(flow.state.database)
    flow.events.clear()
    flow.args.command, flow.args.acceptance_ref = "accept-populated", "owner-test-approval"
    execute(flow)
    assert flow.state.database == before
    assert flow.state.role is None and flow.state.file_mode == 0o700
    assert flow.state.edges == {"operator-edge", "consumer-edge"}
    assert json.loads((flow.root / "release.json").read_text()) == release(NEW)
    assert not (flow.root / "populated-handoff.json").exists()
    assert flow.events.index("drain:pib-runtime") < flow.events.index("file:restore")
    assert flow.events.index("file:restore") < flow.events.index("db:restore")
    assert flow.events.index("verify:" + NEW + ":rw") < flow.events.index(
        "start:operator-edge:" + NEW
    )


@pytest.mark.parametrize("fault", ["after-file-fence", "after-db-fence"])
def test_partial_preparing_failure_recovers_old_application_behind_complete_fence(flow, fault):
    flow.state.fault = fault
    with pytest.raises(ValueError, match="operator loss"):
        execute(flow)
    assert receipt(flow)["phase"] == "PREPARING"
    assert flow.state.file_mode == 0o500
    assert flow.state.edges == set()
    flow.args.command = "rollback-populated"
    execute(flow)
    assert receipt(flow)["phase"] == "PREVIOUS_ACCEPTED_READ_ONLY"
    assert flow.state.role == "on" and flow.state.file_mode == 0o500
    assert flow.state.tag == OLD and flow.state.edges == set()


def test_accept_requires_explicit_reference_and_verified_phase(flow):
    execute(flow)
    flow.args.command = "accept-populated"
    with pytest.raises(ValueError, match="acceptance reference"):
        execute(flow)
    value = receipt(flow)
    value["phase"] = "FENCED"
    flow.module.durable(flow.root / "populated-handoff.json", value)
    flow.args.acceptance_ref = "owner-test-approval"
    with pytest.raises(ValueError, match="Only a verified"):
        execute(flow)
    assert flow.state.role == "on" and flow.state.file_mode == 0o500
    assert flow.state.edges == set()


def test_retained_image_retarget_is_blocked_before_candidate_start(flow):
    flow.state.fault = "retarget-before-start"
    with pytest.raises(ValueError, match="inventory changed"):
        execute(flow)
    assert "start:pib-runtime:" + NEW not in flow.events
    assert flow.state.role == "on" and flow.state.file_mode == 0o500
    assert not flow.state.running


def test_failure_after_accepted_activation_does_not_claim_full_fence_or_kill_work(flow):
    execute(flow)
    flow.state.fault = "accepted-health"
    flow.args.command, flow.args.acceptance_ref = "accept-populated", "owner-test-approval"
    with pytest.raises(ValueError, match="Accepted startup failed"):
        execute(flow)
    assert receipt(flow)["phase"] == "ACCEPTED_FAILURE_NEEDS_DRAIN"
    assert flow.state.running and flow.state.active == 1
    assert flow.state.role == "on" and flow.state.file_mode == 0o700
    assert flow.state.edges == set()
