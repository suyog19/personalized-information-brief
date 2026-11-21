"""Unpaid control-path tests; no Docker, providers, credentials or owner data."""

import json
import subprocess
from types import SimpleNamespace

import pytest

import dev


@pytest.fixture
def installation(monkeypatch, tmp_path):
    monkeypatch.setattr(dev, "STATE", tmp_path)
    return dict(
        version=1,
        root=str(dev.ROOT),
        project=dev.project_name(),
        owner="a" * 32,
        password="b" * 64,
        provision="ready",
        iam="synthetic",
        providers="simulated",
    )


def test_commands_and_independent_modes():
    for name in ("down", "status", "logs", "reset-data"):
        assert dev.parser().parse_args([name]).command == name
    args = dev.parser().parse_args(["up", "--live-providers"])
    assert args.live_providers and not args.platform_iam
    args = dev.parser().parse_args(["up", "--platform-iam"])
    assert args.platform_iam and not args.live_providers
    with pytest.raises(SystemExit):
        dev.parser().parse_args(["up", "--build", "--clean-build"])


@pytest.mark.parametrize(
    "arguments",
    [
        ["up", "--web-port", "0"],
        ["up", "--api-port", "65536"],
        ["up", "--web-port", "9000", "--api-port", "9000"],
        ["up", "--web-port", "9000"],
    ],
)
def test_invalid_or_changed_ports_refused_before_resource_mutations(
    monkeypatch, installation, arguments
):
    monkeypatch.setattr(dev, "check_resources", lambda *a, **kw: pytest.fail("No resource changes"))
    with pytest.raises(dev.Rejected, match="[Pp]orts|ports|differ"):
        dev.up(installation, dev.parser().parse_args(arguments))


def test_initial_ports_reach_both_services_and_are_retained(monkeypatch, installation):
    installation["provision"] = "new"
    monkeypatch.setattr(dev, "check_resources", lambda *a, **kw: None)
    monkeypatch.setattr(dev, "docker", lambda *a, **kw: "")
    monkeypatch.setattr(dev, "status", lambda *a: None)
    monkeypatch.setattr(
        dev, "compose", lambda state, *a, **kw: '{"services":{}}' if a[0] == "config" else ""
    )
    dev.up(
        installation, dev.parser().parse_args(["up", "--web-port", "15174", "--api-port", "18124"])
    )
    saved = dev.load(create=False)
    assert saved["web_port"] == 15174 and saved["api_port"] == 18124
    assert dev.environment(saved)["PIB_HTTP_PORT"] == "18124"
    value = json.loads(dev.overlay(saved).read_text())
    assert value["services"]["web"]["ports"] == ["127.0.0.1:15174:5173"]


def test_legacy_demo_start_does_not_invent_a_bundle_selection(monkeypatch, installation):
    installation.update(demo=True, demo_budget_usd=100, iam="simulated_email")
    monkeypatch.setattr(dev, "check_resources", lambda *a, **kw: None)
    monkeypatch.setattr(dev, "docker", lambda *a, **kw: "")
    monkeypatch.setattr(dev, "status", lambda *a: None)
    monkeypatch.setattr(
        dev, "compose", lambda state, *a, **kw: '{"services":{}}' if a[0] == "config" else ""
    )
    dev.up(installation, dev.parser().parse_args(["up"]))
    saved = dev.load(create=False)
    assert "demo_snapshot_library" not in saved
    setup = json.loads(dev.overlay(saved).read_text())["services"]["demo-setup"]
    assert "--snapshot-library" not in setup["command"]


def test_demo_update_stops_serving_before_read_only_idle_check(monkeypatch, installation):
    installation.update(demo=True, demo_budget_usd=100)
    calls = []
    monkeypatch.setattr(dev, "check_resources", lambda *a: None)
    monkeypatch.setattr(dev, "compose", lambda state, *a: calls.append(a))
    dev.prepare_demo_update(installation)
    assert calls[0] == ("stop", "web", "pii-runtime")
    assert calls[1][-1] == "--check-idle" and "demo-setup" in calls[1]


@pytest.mark.parametrize(
    "arguments,images,expected",
    [
        (["up"], "runtime:local\nweb:local", None),
        (["up"], "runtime:local", ("build", "web")),
        (["up", "--build"], "runtime:local\nweb:local", ("build", "pii-runtime", "web")),
        (["up", "--clean-build"], "", ("build", "--no-cache", "pii-runtime", "web")),
    ],
)
def test_build_and_start_order(monkeypatch, installation, arguments, images, expected):
    calls = []
    config = {
        "services": {
            "pii-runtime": {"image": "runtime:local", "build": "."},
            "web": {"image": "web:local", "build": "web"},
        }
    }

    def compose(state, *args, **kwargs):
        calls.append(args)
        return json.dumps(config) if args[0] == "config" else ""

    monkeypatch.setattr(dev, "compose", compose)
    monkeypatch.setattr(dev, "docker", lambda *a, **kw: images)
    monkeypatch.setattr(dev, "check_resources", lambda *a, **kw: None)
    monkeypatch.setattr(dev, "status", lambda *a: None)
    dev.up(installation, dev.parser().parse_args(arguments))
    builds = [a for a in calls if a[0] == "build"]
    assert builds == ([] if expected is None else [expected])
    assert calls[-2] == ("run", "--rm", "--no-deps", "secret-check")
    assert calls[-1][0] == "up" and "--no-build" in calls[-1] and "--wait" in calls[-1]
    assert not any("secret-provision" in a or "volume" in a for a in calls)


def test_first_provision_is_single_attempt(monkeypatch, installation):
    installation["provision"] = "new"
    calls = []

    def compose(state, *args, **kw):
        calls.append(args)
        if args[0] == "config":
            return '{"services": {}}'
        if "secret-provision" in args:
            raise dev.Rejected("Interrupted")
        return ""

    monkeypatch.setattr(dev, "compose", compose)
    monkeypatch.setattr(dev, "docker", lambda *a, **kw: "")
    monkeypatch.setattr(dev, "check_resources", lambda *a, **kw: None)
    with pytest.raises(dev.Rejected, match="Interrupted"):
        dev.up(installation, dev.parser().parse_args(["up"]))
    saved = dev.load(create=False)
    assert saved["provision"] == "started"
    with pytest.raises(dev.Rejected, match="interrupted"):
        dev.up(saved, dev.parser().parse_args(["up"]))
    assert sum("secret-provision" in c for c in calls) == 1


def test_switching_mode_stops_old_worker_before_build_or_validation(monkeypatch, installation):
    calls = []
    monkeypatch.setattr(dev, "environment", lambda *a, **kw: {})
    monkeypatch.setattr(dev, "check_resources", lambda *a, **kw: None)
    monkeypatch.setattr(dev, "compose", lambda state, *a, **kw: calls.append(a))

    def invalid_overlay(*args, **kwargs):
        assert calls == [("stop", "pii-runtime", "web")]
        raise dev.Rejected("candidate configuration invalid")

    monkeypatch.setattr(dev, "overlay", invalid_overlay)
    with pytest.raises(dev.Rejected, match="candidate configuration"):
        dev.up(installation, dev.parser().parse_args(["up", "--platform-iam"]))


def test_mode_environment_does_not_inherit_authority(monkeypatch, installation):
    for name in (
        "OPENAI_API_KEY",
        "ANTHROPIC_API_KEY",
        "AWS_ACCESS_KEY_ID",
        "PIB_LOCAL_ACCEPTANCE_LEDGER",
        "COMPOSE_FILE",
    ):
        monkeypatch.setenv(name, "do-not-inherit")
    env = dev.environment(installation)
    assert all(
        name not in env
        for name in ("OPENAI_API_KEY", "ANTHROPIC_API_KEY", "AWS_ACCESS_KEY_ID", "COMPOSE_FILE")
    )
    assert "PIB_LOCAL_ACCEPTANCE_LEDGER" not in env
    installation["iam"] = "platform"
    with pytest.raises(dev.Rejected, match="workload session"):
        dev.environment(installation, require_iam=True)
    # Stopping an expired Platform installation never needs AWS.
    dev.environment(installation)


def test_workbench_allowlist_is_forwarded_only_for_academic_demo(monkeypatch, installation):
    name = "PIB_RESEARCH_WORKBENCH_DEV_OWNERS"
    demo = {**installation, "demo": True, "iam": "simulated_email"}
    monkeypatch.delenv(name, raising=False)
    assert name not in dev.environment(demo)

    owner = "local-demo:" + demo["owner"] + ":" + "a" * 64
    monkeypatch.setenv(name, owner)
    assert dev.environment(demo)[name] == owner
    assert name not in dev.environment(installation)
    assert name not in dev.environment({**installation, "iam": "platform"})


def test_relaxed_source_passage_opt_in_is_forwarded_only_for_academic_demo(
    monkeypatch, installation
):
    name = "PIB_DEMO_RELAX_SOURCE_PASSAGE_CHECK"
    demo = {**installation, "demo": True, "iam": "simulated_email"}
    monkeypatch.delenv(name, raising=False)
    assert name not in dev.environment(demo)

    monkeypatch.setenv(name, "1")
    assert dev.environment(demo)[name] == "1"
    assert name not in dev.environment(installation)
    assert name not in dev.environment({**installation, "iam": "platform"})


def test_overlay_isolates_network_storage_and_proxies(installation):
    path = dev.overlay(installation, dev.parser().parse_args(["up"]))
    value = json.loads(path.read_text())
    assert value["networks"]["default"]["name"] == installation["project"]
    assert all(service["platform"] == "linux/amd64" for service in value["services"].values())
    assert "egress" not in value["networks"]
    for name in dev.RESOURCES:
        assert value["volumes"][name] == {
            "name": installation["project"] + "-" + name,
            "external": True,
        }
    runtime = value["services"]["pii-runtime"]
    assert runtime["environment"]["PIB_RESEARCH_CONFIGURATION"] == ""
    assert runtime["environment"]["PIB_LOCAL_ACCEPTANCE_LEDGER"] == ""
    assert all("local-dev-private/acceptance" not in v["source"] for v in runtime["volumes"])
    web = value["services"]["web"]
    assert web["ports"] == ["127.0.0.1:5174:5173"]
    assert web["environment"]["PIB_AUTH_TARGET"] == "http://pii-runtime:8000"
    installation["iam"] = "platform"
    value = json.loads(dev.overlay(installation).read_text())
    assert (
        value["services"]["web"]["environment"]["PIB_AUTH_TARGET"]
        == "https://api-dev.suyogjoshi.com"
    )
    assert value["services"]["pii-runtime"]["environment"]["PIB_DEV_PROVIDERS"] == "simulated"


def test_live_requires_explicit_files_every_time(installation):
    installation["providers"] = "live"
    with pytest.raises(dev.Rejected, match="grants no spending"):
        dev.overlay(installation, dev.parser().parse_args(["up", "--live-providers"]))


def test_cloud_overlay_uses_a_static_edge_and_isolated_demo_stores(installation):
    installation.update(
        demo=True,
        demo_budget_usd=4,
        iam="simulated_email",
        providers="live",
        subnet="10.254.222.0/27",
        cloud={"origin": "https://demo.example.test", "sha": "c" * 40},
    )
    overlay = json.loads(dev.overlay(installation).read_text())
    services = overlay["services"]
    edge = services["web"]
    runtime = services["pii-runtime"]
    assert edge["ports"] == ["0.0.0.0:443:443"]
    assert edge["volumes"] == [
        {
            "type": "bind",
            "source": str(dev.ROOT.parent.parent / "caddy/data"),
            "target": "/data",
            "bind": {"create_host_path": False},
        }
    ]
    assert edge["tmpfs"] == ["/config"]
    assert edge["build"]["dockerfile"].endswith("/Dockerfile.academic")
    assert runtime["environment"]["PIB_ACADEMIC_CLOUD_PROXY"] == "10.254.222.2"
    assert edge["networks"]["default"]["ipv4_address"] == "10.254.222.2"
    assert set(overlay["networks"]) == {"default"}
    assert overlay["networks"]["default"]["ipam"]["config"][0]["ip_range"] == "10.254.222.16/28"
    assert (
        runtime["environment"]["PIB_LOCAL_ACCEPTANCE_LEDGER"]
        == "/demo/accounting/model-ledger.json"
    )
    assert all(
        volume["name"].startswith(installation["project"]) for volume in overlay["volumes"].values()
    )
    assert (
        dev.cloud_volume_path(installation, "postgres-data")
        == dev.ROOT.parent / "data/postgres-data"
    )
    assert dev.ROOT.parent not in dev.cloud_volume_path(installation, "demo-source-policy").parents


def test_only_cloud_edge_may_publish_public_https():
    port = {"host_ip": "0.0.0.0", "published": "443", "target": 443, "protocol": "tcp"}
    dev.check_demo_publications({"web": {"ports": [port]}}, cloud=True)
    with pytest.raises(dev.Rejected, match="loopback"):
        dev.check_demo_publications({"web": {"ports": [port]}}, cloud=False)
    with pytest.raises(dev.Rejected, match="loopback"):
        dev.check_demo_publications({"pii-runtime": {"ports": [port]}}, cloud=True)
    with pytest.raises(dev.Rejected, match="loopback"):
        dev.check_demo_publications({"web": {"ports": [{**port, "target": 8000}]}}, cloud=True)
    with pytest.raises(dev.Rejected, match="host networking"):
        dev.check_demo_publications({"web": {"network_mode": "host"}}, cloud=True)


def test_cloud_refuses_start_before_legacy_project_is_retired(monkeypatch, installation):
    installation["cloud"] = {"origin": "https://demo.example.test"}
    monkeypatch.setattr(dev, "docker", lambda *args, **kwargs: "legacy-container")
    with pytest.raises(dev.Rejected, match="Retire the legacy"):
        dev.up(installation, dev.parser().parse_args(["up"]))


def test_live_file_mounts_are_explicit_and_preserve_accounting(installation, tmp_path):
    installation.update(iam="platform", providers="live")
    programme, ledger = tmp_path / "programme.json", tmp_path / "ledger.json"
    programme.write_text("{}")
    ledger.write_text("{}")
    args = dev.parser().parse_args(
        ["up", "--live-providers", "--research-config", str(programme), "--ledger", str(ledger)]
    )
    value = json.loads(dev.overlay(installation, args).read_text())
    runtime = value["services"]["pii-runtime"]
    assert runtime["environment"]["PIB_RESEARCH_CONFIGURATION"] == "/live/research.json"
    assert runtime["environment"]["PIB_LOCAL_ACCEPTANCE_LEDGER"] == "/live-accounting/ledger.json"
    assert "local_knowledge_privacy" in runtime["environment"]["PIB_LOCAL_KNOWLEDGE_POLICY_MODULE"]
    assert programme.read_text() == ledger.read_text() == "{}"


@pytest.mark.parametrize("names", [[], ["postgres-data"]])
def test_missing_or_partial_storage_is_never_recreated(monkeypatch, installation, names):
    calls = []

    def docker(*args, **kwargs):
        calls.append(args)
        return "\n".join(installation["project"] + "-" + n for n in names)

    monkeypatch.setattr(dev, "docker", docker)
    with pytest.raises(dev.Rejected):
        dev.check_resources(installation, create=True)
    assert not any("create" in c or "rm" in c for c in calls)


def test_unknown_volume_is_never_adopted_or_reset(monkeypatch, installation):
    def docker(*args, **kwargs):
        if args[:2] == ("network", "ls"):
            return ""
        if args[:2] == ("volume", "ls"):
            return "\n".join(dev.volume_names(installation))
        if args[:2] == ("volume", "inspect"):
            return '[{"Labels": {}}]'
        pytest.fail("Unexpected mutation")

    monkeypatch.setattr(dev, "docker", docker)
    with pytest.raises(dev.Rejected, match="not owned"):
        dev.reset(installation)


def test_reset_requires_exact_confirmation(monkeypatch, installation):
    monkeypatch.setattr(dev, "check_resources", lambda *a, **kw: None)
    monkeypatch.setattr("builtins.input", lambda *a: "yes")
    monkeypatch.setattr(dev, "docker", lambda *a, **kw: pytest.fail("No destructive command"))
    with pytest.raises(dev.Rejected, match="cancelled"):
        dev.reset(installation)


def test_live_history_blocks_reset_even_after_return_to_simulation(monkeypatch, installation):
    installation["live_selected"] = True
    monkeypatch.setattr(dev, "check_resources", lambda *a, **kw: None)
    monkeypatch.setattr(
        dev, "compose", lambda state, *a, **kw: '{"services": {}}' if a[0] == "config" else ""
    )
    monkeypatch.setattr(dev, "docker", lambda *a, **kw: "")
    monkeypatch.setattr(dev, "status", lambda *a: None)
    dev.up(installation, dev.parser().parse_args(["up"]))
    saved = dev.load(create=False)
    assert saved["providers"] == "simulated" and saved["live_selected"]
    monkeypatch.setattr(
        "builtins.input", lambda *a: pytest.fail("No destructive confirmation allowed")
    )
    with pytest.raises(dev.Rejected, match="owner/security review"):
        dev.reset(saved)


def test_reset_selects_complete_owned_boundary_and_marks_interruption(monkeypatch, installation):
    dev.save(installation)
    dev.overlay(installation)
    calls = []
    monkeypatch.setattr(dev, "check_resources", lambda *a, **kw: None)
    monkeypatch.setattr("builtins.input", lambda *a: "RESET " + installation["project"])
    monkeypatch.setattr(dev, "compose", lambda state, *args: calls.append(args))

    def docker(*args, **kw):
        calls.append(args)
        if args[:2] == ("volume", "rm"):
            assert list(args[2:]) == dev.volume_names(installation)
            assert dev.load(create=False)["provision"] == "resetting"
            raise dev.Rejected("interrupted deletion")
        return ""

    monkeypatch.setattr(dev, "docker", docker)
    with pytest.raises(dev.Rejected, match="interrupted"):
        dev.reset(installation)
    assert ("down",) in calls
    assert dev.load(create=False)["provision"] == "resetting"


def test_foreign_container_prevents_reset(monkeypatch, installation):
    monkeypatch.setattr(dev, "check_resources", lambda *a, **kw: None)
    monkeypatch.setattr("builtins.input", lambda *a: "RESET " + installation["project"])

    def docker(*args, **kw):
        if args[0] == "ps":
            return "foreign-container"
        if args[0] == "inspect":
            return '[{"Config": {"Labels": {}}}]'
        pytest.fail("No destructive operation allowed")

    monkeypatch.setattr(dev, "docker", docker)
    with pytest.raises(dev.Rejected, match="foreign container"):
        dev.reset(installation)


def test_unknown_network_is_not_adopted(monkeypatch, installation):
    def docker(*args, **kw):
        if args[:2] == ("network", "ls"):
            return installation["project"]
        if args[:2] == ("network", "inspect"):
            return '[{"Labels": {}}]'
        pytest.fail("Unknown network must stop all mutations")

    monkeypatch.setattr(dev, "docker", docker)
    with pytest.raises(dev.Rejected, match="Unknown network"):
        dev.check_resources(installation, create=True)


def test_corrupt_state_is_never_replaced(installation):
    path = dev.STATE / "state.json"
    path.write_text("incomplete JSON")
    with pytest.raises(dev.Rejected, match="Invalid launcher state"):
        dev.load(create=True)
    assert path.read_text() == "incomplete JSON"


def test_docker_errors_do_not_expose_captured_secrets(monkeypatch):
    monkeypatch.setattr(
        dev.subprocess,
        "run",
        lambda *a, **kw: SimpleNamespace(returncode=1, stdout="secret", stderr="secret"),
    )
    with pytest.raises(dev.Rejected) as error:
        dev.docker("info", capture=True)
    assert "secret" not in str(error.value)

    def missing(*args, **kwargs):
        raise FileNotFoundError()

    monkeypatch.setattr(dev.subprocess, "run", missing)
    with pytest.raises(dev.Rejected, match="Install Docker"):
        dev.docker("info")


def test_missing_docker_is_actionable(monkeypatch, capsys, tmp_path):
    monkeypatch.setattr(dev, "STATE", tmp_path)
    monkeypatch.setattr(dev.sys, "argv", ["dev.py", "up"])
    monkeypatch.setattr(dev.shutil, "which", lambda name: None)
    assert dev.main() == 1
    assert "Install Docker" in capsys.readouterr().err


def test_compose_failure_is_not_ignored(monkeypatch):
    monkeypatch.setattr(dev.subprocess, "run", lambda *a, **kw: subprocess.CompletedProcess(a, 3))
    with pytest.raises(dev.Rejected):
        dev.docker("compose", "up")


@pytest.mark.parametrize(
    "command",
    [
        ["up"],
        ["up", "--build"],
        ["up", "--clean-build"],
        ["down"],
        ["reset-data"],
        ["initialize-knowledge"],
        ["invalidate-knowledge"],
        ["knowledge-preflight"],
        ["restart-app"],
    ],
)
def test_mutation_locks_before_any_state_or_docker_read(monkeypatch, installation, command):
    from contextlib import contextmanager

    held = False

    @contextmanager
    def lock():
        nonlocal held
        held = True
        try:
            yield
        finally:
            held = False

    def docker(*args, **kwargs):
        assert held
        return "linux" if args[0] == "info" else ""

    def load(**kwargs):
        assert held
        raise dev.Rejected("test failure while held")

    monkeypatch.setattr(dev, "installation_lock", lock)
    monkeypatch.setattr(dev, "docker", docker)
    monkeypatch.setattr(dev, "load", load)
    monkeypatch.setattr(dev.shutil, "which", lambda name: "docker")
    monkeypatch.setattr(dev.sys, "argv", ["dev.py", *command])
    assert dev.main() == 1
    assert not held


def test_synthetic_conversation_binding_rejected_before_resources(monkeypatch, installation):
    monkeypatch.setattr(
        dev, "check_resources", lambda *a, **kw: pytest.fail("No resource mutation")
    )
    args = dev.parser().parse_args(
        [
            "up",
            "--live-providers",
            "--financial-binding",
            "binding.json",
            "--ledger",
            "ledger.json",
        ]
    )
    with pytest.raises(
        dev.Rejected, match="v0.1 conversation financial bindings require --platform-iam"
    ):
        dev.up(installation, args)


def test_live_access_preflight_is_unprivileged_and_actionable(monkeypatch, installation):
    def compose(state, *args, **kwargs):
        assert args[:7] == (
            "run",
            "--rm",
            "--no-deps",
            "--user",
            "10001:10001",
            "--entrypoint",
            "python",
        )
        assert kwargs["capture"]
        raise dev.Rejected("Docker run failed")

    monkeypatch.setattr(dev, "compose", compose)
    with pytest.raises(dev.Rejected, match="UID/GID 10001"):
        dev.check_live_access(installation)


def test_live_permission_failure_precedes_provision_and_deployment(monkeypatch, installation):
    installation["provision"] = "new"
    calls = []
    monkeypatch.setattr(dev, "environment", lambda *a, **kw: {})
    monkeypatch.setattr(dev, "check_resources", lambda *a, **kw: None)
    monkeypatch.setattr(dev, "docker", lambda *a, **kw: "")
    monkeypatch.setattr(dev, "overlay", lambda *a: None)

    def compose(state, *args, **kw):
        calls.append(args)
        return '{"services": {}}'

    def denied(state):
        raise dev.Rejected("UID/GID 10001 cannot write")

    monkeypatch.setattr(dev, "compose", compose)
    monkeypatch.setattr(dev, "check_live_access", denied)
    with pytest.raises(dev.Rejected, match="10001"):
        dev.up(installation, dev.parser().parse_args(["up", "--platform-iam", "--live-providers"]))
    assert installation["provision"] == "new"
    assert not any(a[0] in ("run", "up") for a in calls)


def test_knowledge_operator_uses_private_directory_and_runtime_cannot_write(installation):
    value = json.loads(dev.overlay(installation).read_text())
    runtime = value["services"]["pii-runtime"]
    assert (
        runtime["environment"]["PIB_LOCAL_KNOWLEDGE_AUTHORITY"] == "/local-knowledge/authority.json"
    )
    assert runtime["environment"]["PIB_LOCAL_KNOWLEDGE_POLICY_MODULE"].endswith(
        ".local_knowledge_privacy"
    )
    mount = next(v for v in runtime["volumes"] if v["target"] == "/local-knowledge")
    assert mount["read_only"]
    assert mount["source"] == str(dev.STATE / "knowledge-authority")
    operator = value["services"]["knowledge-setup"]
    assert operator["image"] == installation["project"] + "-runtime:local"
    assert operator["labels"][dev.LABEL] == installation["owner"]
    assert operator["volumes"] == [
        {"type": "bind", "source": mount["source"], "target": "/local-knowledge"}
    ]
    assert "pii_migrator" in operator["environment"]["PIB_POSTGRES_DSN"]
    assert not (dev.STATE / "knowledge-authority" / "authority.json").exists()


@pytest.mark.parametrize(
    "command,operation",
    [
        ("initialize-knowledge", "initialize"),
        ("invalidate-knowledge", "invalidate"),
        ("knowledge-preflight", None),
    ],
)
def test_knowledge_commands_preserve_saved_live_configuration(
    monkeypatch,
    installation,
    command,
    operation,
):
    dev.overlay(installation)
    before = (dev.STATE / "compose.json").read_bytes()
    calls = []
    monkeypatch.setattr(dev, "compose", lambda state, *a: calls.append(a))
    monkeypatch.setattr(dev, "overlay", lambda *a: pytest.fail("Do not replace saved live mounts"))
    assert dev.parser().parse_args([command]).command == command
    dev.knowledge_command(installation, command)
    if operation:
        assert calls == [("run", "--rm", "--no-deps", "-T", "knowledge-setup", operation)]
    else:
        assert calls == [
            (
                "exec",
                "-T",
                "pii-runtime",
                "python",
                "-m",
                "pib.bootstrap.developer_knowledge",
            )
        ]
    assert (dev.STATE / "compose.json").read_bytes() == before


def test_knowledge_commands_reject_old_configuration_without_mutation(monkeypatch, installation):
    (dev.STATE / "compose.json").write_text('{"services": {}}')
    monkeypatch.setattr(dev, "compose", lambda *a: pytest.fail("No container changes"))
    with pytest.raises(dev.Rejected, match="launcher up --build first"):
        dev.knowledge_command(installation, "initialize-knowledge")


def test_first_platform_start_does_not_stop_missing_overlay(monkeypatch, installation):
    installation["provision"] = "new"
    calls = []
    monkeypatch.setattr(dev, "environment", lambda *a, **kw: {})
    monkeypatch.setattr(dev, "check_resources", lambda *a, **kw: None)
    monkeypatch.setattr(dev, "docker", lambda *a, **kw: "")
    monkeypatch.setattr(dev, "status", lambda *a: None)

    def compose(state, *args, **kw):
        assert (dev.STATE / "compose.json").exists()
        calls.append(args)
        return '{"services": {}}'

    monkeypatch.setattr(dev, "compose", compose)
    dev.up(installation, dev.parser().parse_args(["up", "--platform-iam"]))
    assert not any(a[0] == "stop" for a in calls)
    assert not any("knowledge-setup" in a for a in calls)


def test_disposable_reset_removes_only_its_knowledge_marker(monkeypatch, installation):
    dev.save(installation)
    dev.overlay(installation)
    authority = dev.STATE / "knowledge-authority" / "authority.json"
    authority.write_text("disposable marker")
    unrelated = dev.STATE / "keep.json"
    unrelated.write_text("preserve")
    monkeypatch.setattr(dev, "check_resources", lambda *a: None)
    monkeypatch.setattr(dev, "compose", lambda *a: "")
    monkeypatch.setattr(dev, "docker", lambda *a, **kw: "")
    monkeypatch.setattr("builtins.input", lambda *a: "RESET " + installation["project"])
    dev.reset(installation)
    assert not authority.exists()
    assert unrelated.read_text() == "preserve"


def test_restart_recreates_only_runtime_without_replacing_configuration(monkeypatch, installation):
    calls = []
    monkeypatch.setattr(dev.sys, "argv", ["dev.py", "restart-app"])
    monkeypatch.setattr(dev.shutil, "which", lambda name: "docker")
    monkeypatch.setattr(dev, "load", lambda **kw: installation)
    monkeypatch.setattr(dev, "check_resources", lambda *a: None)
    monkeypatch.setattr(dev, "environment", lambda state, **kw: calls.append(kw))
    monkeypatch.setattr(dev, "docker", lambda *a, **kw: "linux" if a[0] == "info" else "")
    monkeypatch.setattr(dev, "compose", lambda state, *a: calls.append(a))
    monkeypatch.setattr(dev, "overlay", lambda *a: pytest.fail("Preserve saved live mounts"))
    assert dev.main() == 0
    assert calls == [
        {"require_iam": True},
        (
            "up",
            "-d",
            "--no-build",
            "--no-deps",
            "--force-recreate",
            "--wait",
            "--wait-timeout",
            "120",
            "pii-runtime",
        ),
    ]


@pytest.mark.parametrize("refuse", [False, True])
def test_dual_release_selection_reuses_idle_guard_and_never_repairs(
    monkeypatch, installation, refuse
):
    from pib.bootstrap.demo_snapshots import COMPLETE_T0_RELEASE, DUAL_CHOICE, REBENCH_RELEASE

    installation.update(
        demo=True, demo_budget_usd=100, iam="simulated_email", demo_snapshot_library=DUAL_CHOICE
    )
    calls = []
    monkeypatch.setattr(dev, "check_resources", lambda *a: None)

    def compose(state, *args):
        calls.append(args)
        if refuse and "--select-release" in args:
            raise dev.Rejected("injected operator refusal")

    monkeypatch.setattr(dev, "compose", compose)
    args = dev.parser().parse_args(
        [
            "select-snapshot-release",
            "--release",
            REBENCH_RELEASE,
            "--expected",
            COMPLETE_T0_RELEASE,
        ]
    )
    if refuse:
        with pytest.raises(dev.Rejected, match="operator refusal"):
            dev.select_snapshot_release(installation, args)
        assert not any(c[0] == "up" for c in calls)
    else:
        dev.select_snapshot_release(installation, args)
        assert calls[-1][0] == "up" and "--no-build" in calls[-1]
    assert calls[0] == ("stop", "web", "pii-runtime")
    assert calls[1][-1] == "--check-idle"
    assert "--select-release" in calls[2]
    assert not any("--upgrade-limits" in c for c in calls)


def test_release_selection_rejects_legacy_and_foreign_pair_before_stopping(
    monkeypatch, installation
):
    monkeypatch.setattr(dev, "compose", lambda *a: pytest.fail("No Docker mutation"))
    args = dev.parser().parse_args(
        [
            "select-snapshot-release",
            "--release",
            "0" * 64,
            "--expected",
            "1" * 64,
        ]
    )
    with pytest.raises(dev.Rejected, match="exact pair"):
        dev.select_snapshot_release(installation, args)
