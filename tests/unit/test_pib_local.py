"""Real local Git and OS-lock checks; no Docker or charge-bearing transports."""

import importlib.util
import json
import multiprocessing
import os
import socket
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

import dev

SCRIPT = Path(__file__).resolve().parents[2] / "pib-local.py"


def load():
    spec = importlib.util.spec_from_file_location("pib_local", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def bootstrap():
    return load()


@pytest.fixture
def remote(tmp_path, bootstrap, monkeypatch):
    remote = tmp_path / "official repository"
    subprocess.run(
        ["git", "init", "--initial-branch=main", str(remote)], check=True, capture_output=True
    )
    for key, value in (("user.name", "Bootstrap test"), ("user.email", "test@example.invalid")):
        bootstrap.git(remote, "config", key, value)
    (remote / ".gitignore").write_text("local-dev-private/\n")
    (remote / "readme.txt").write_text("initial\n")
    bootstrap.git(remote, "add", ".")
    bootstrap.git(remote, "commit", "-m", "Initial fixture")
    bootstrap.git(remote, "branch", "feat/example")
    monkeypatch.setattr(bootstrap, "REPOSITORY", str(remote))
    return remote


def arguments(bootstrap, directory, *extra):
    return bootstrap.parser().parse_args(["setup", "--directory", str(directory), *extra])


def test_default_main_even_when_invoked_inside_feature_checkout(
    bootstrap, remote, tmp_path, monkeypatch
):
    bootstrap.git(remote, "switch", "feat/example")
    (remote / "readme.txt").write_text("feature\n")
    bootstrap.git(remote, "commit", "-am", "Feature fixture")
    monkeypatch.chdir(remote)
    directory = tmp_path / "demo with spaces"
    directory.mkdir()
    record = bootstrap.new_record(directory, arguments(bootstrap, directory))
    source = bootstrap.prepare_source(directory, record)
    assert record["branch"] == "main"
    assert (source / "readme.txt").read_text() == "initial\n"
    assert bootstrap.git(source, "config", "core.autocrlf") == "false"
    assert record["providers"] == "live"
    assert bootstrap.read(directory) == record


def test_explicit_branch_and_repeat_setup_pin_revision(bootstrap, remote, tmp_path):
    directory = tmp_path / "demo"
    directory.mkdir()
    args = arguments(bootstrap, directory, "--branch", "feat/example", "--providers", "simulated")
    record = bootstrap.new_record(directory, args)
    source = bootstrap.prepare_source(directory, record)
    original = record["revision"]
    bootstrap.git(remote, "switch", "feat/example")
    (remote / "readme.txt").write_text("new branch head\n")
    bootstrap.git(remote, "commit", "-am", "Later fixture")
    bootstrap.prepare_source(directory, record)
    assert record["revision"] == original
    assert (source / "readme.txt").read_text() == "initial\n"


def test_dirty_checkout_origin_change_and_revision_change_refused(bootstrap, remote, tmp_path):
    directory = tmp_path / "demo"
    directory.mkdir()
    record = bootstrap.new_record(directory, arguments(bootstrap, directory))
    source = bootstrap.prepare_source(directory, record)
    (source / "new-user-file.txt").write_text("retain this")
    with pytest.raises(bootstrap.SetupError, match="local changes"):
        bootstrap.verify_source(source, record)
    (source / "new-user-file.txt").unlink()
    bootstrap.git(source, "remote", "set-url", "origin", "https://example.invalid/repo")
    with pytest.raises(bootstrap.SetupError, match="origin changed"):
        bootstrap.verify_source(source, record)


def test_missing_branch_never_falls_back_to_main(bootstrap, remote, tmp_path):
    directory = tmp_path / "demo"
    directory.mkdir()
    record = bootstrap.new_record(directory, arguments(bootstrap, directory, "--branch", "absent"))
    with pytest.raises(bootstrap.SetupError, match="fetch failed"):
        bootstrap.prepare_source(directory, record)
    assert record["revision"] is None
    assert not (directory / "source/local-dev-private").exists()


@pytest.mark.parametrize(
    "branch", ["--upload-pack=evil", "main;echo injected", "../main", "main~1", ""]
)
def test_invalid_branch_arguments(bootstrap, branch):
    with pytest.raises(bootstrap.SetupError):
        bootstrap.check_branch(branch)


def test_network_failure_preserves_source_and_can_retry_before_provisioning(
    bootstrap,
    remote,
    tmp_path,
    monkeypatch,
):
    directory = tmp_path / "demo"
    directory.mkdir()
    record = bootstrap.new_record(directory, arguments(bootstrap, directory))
    bootstrap.save(directory, record)
    real_fetch = bootstrap.fetch
    monkeypatch.setattr(bootstrap, "fetch", Mock(side_effect=bootstrap.SetupError("offline")))
    with pytest.raises(bootstrap.SetupError, match="offline"):
        bootstrap.prepare_source(directory, record)
    assert bootstrap.read(directory)["revision"] is None
    monkeypatch.setattr(bootstrap, "fetch", real_fetch)
    assert bootstrap.prepare_source(directory, record).is_dir()


def test_branch_switch_nonempty_directory_and_pending_update_refused(
    bootstrap, tmp_path, monkeypatch
):
    monkeypatch.setattr(bootstrap, "prerequisites", lambda: None)
    directory = tmp_path / "demo"
    directory.mkdir()
    (directory / "user.txt").write_text("keep")
    assert bootstrap.main(["setup", "--directory", str(directory)]) == 1
    assert (directory / "user.txt").read_text() == "keep"
    (directory / "user.txt").unlink()
    record = bootstrap.new_record(
        directory, arguments(bootstrap, directory, "--branch", "feat/example")
    )
    bootstrap.save(directory, record)
    monkeypatch.setattr(
        bootstrap, "prepare_source", Mock(side_effect=AssertionError("no source changes"))
    )
    assert bootstrap.main(["setup", "--directory", str(directory)]) == 1
    record.update(branch="main", phase="updating")
    bootstrap.save(directory, record)
    assert bootstrap.main(["setup", "--directory", str(directory)]) == 1


def test_occupied_port_fails_without_docker_mutation(bootstrap):
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        listener.listen()
        occupied = listener.getsockname()[1]
        module = SimpleNamespace(check_resources=Mock(), docker=Mock())
        with pytest.raises(bootstrap.SetupError, match="occupied"):
            bootstrap.check_ports(
                module, {"provision": "new"}, {"web_port": occupied, "api_port": 1}
            )
        module.check_resources.assert_not_called()
        module.docker.assert_not_called()


def lock_competitor(directory, results):
    module = load()
    try:
        with module.installation_lock(Path(directory)):
            results.put("entered")
    except module.SetupError:
        results.put("busy")


def test_real_process_lock_excludes_concurrent_setup_and_releases_after_exit(bootstrap, tmp_path):
    context = multiprocessing.get_context("spawn")
    results = context.Queue()
    with bootstrap.installation_lock(tmp_path):
        process = context.Process(target=lock_competitor, args=(str(tmp_path), results))
        process.start()
        process.join(15)
        assert process.exitcode == 0
        assert results.get(timeout=5) == "busy"
    with bootstrap.installation_lock(tmp_path):
        assert (tmp_path / "operation.lock").exists()


def test_start_builds_changed_source_and_retains_saved_provider_settings(
    bootstrap, tmp_path, monkeypatch
):
    from contextlib import nullcontext

    state = {"provision": "ready", "demo": True, "providers": "simulated"}
    module = SimpleNamespace(
        installation_lock=nullcontext,
        load=lambda **kw: state,
        parser=dev.parser,
        up=Mock(),
        Rejected=dev.Rejected,
    )
    monkeypatch.setattr(bootstrap, "launcher", lambda source: module)
    monkeypatch.setattr(bootstrap, "check_ports", Mock())
    monkeypatch.setattr(bootstrap, "readiness", Mock())
    record = bootstrap.new_record(tmp_path, arguments(bootstrap, tmp_path))
    record["revision"] = "a" * 40
    bootstrap.start(tmp_path, tmp_path, record, create=False, open_browser=False)
    selected = module.up.call_args.args[1]
    assert selected.build and selected.providers is None
    assert record["built_revision"] == record["revision"]
    module.up.reset_mock()
    bootstrap.start(tmp_path, tmp_path, record, create=False, open_browser=False)
    assert not module.up.call_args.args[1].build


def test_failed_start_never_records_successful_build(bootstrap, tmp_path, monkeypatch):
    from contextlib import nullcontext

    module = SimpleNamespace(
        installation_lock=nullcontext,
        load=lambda **kw: {"provision": "new"},
        parser=dev.parser,
        up=Mock(side_effect=dev.Rejected("protected state missing")),
        Rejected=dev.Rejected,
    )
    monkeypatch.setattr(bootstrap, "launcher", lambda source: module)
    monkeypatch.setattr(bootstrap, "check_ports", Mock())
    record = bootstrap.new_record(tmp_path, arguments(bootstrap, tmp_path))
    record["revision"] = "a" * 40
    with pytest.raises(bootstrap.SetupError, match="protected state"):
        bootstrap.start(tmp_path, tmp_path, record, create=True, open_browser=False)
    assert record["built_revision"] is None


def test_update_checks_idle_before_replacing_source(bootstrap, remote, tmp_path, monkeypatch):
    from contextlib import nullcontext

    directory = tmp_path / "demo"
    directory.mkdir()
    record = bootstrap.new_record(directory, arguments(bootstrap, directory))
    source = bootstrap.prepare_source(directory, record)
    original = record["revision"]
    (remote / "readme.txt").write_text("updated\n")
    bootstrap.git(remote, "commit", "-am", "Update fixture")

    def stopped(state):
        assert bootstrap.git(source, "rev-parse", "HEAD") == original

    module = SimpleNamespace(
        installation_lock=nullcontext,
        load=lambda **kw: {},
        prepare_demo_update=Mock(side_effect=stopped),
        Rejected=dev.Rejected,
    )
    monkeypatch.setattr(bootstrap, "launcher", lambda source: module)
    bootstrap.update(directory, source, record)
    module.prepare_demo_update.assert_called_once()
    assert record["revision"] != original and record["phase"] == "ready"
    assert (source / "readme.txt").read_text() == "updated\n"


def test_unsettled_work_blocks_update_without_source_or_record_changes(
    bootstrap,
    remote,
    tmp_path,
    monkeypatch,
):
    from contextlib import nullcontext

    directory = tmp_path / "demo"
    directory.mkdir()
    record = bootstrap.new_record(directory, arguments(bootstrap, directory))
    source = bootstrap.prepare_source(directory, record)
    original = (directory / "installation.json").read_bytes()
    (remote / "readme.txt").write_text("updated\n")
    bootstrap.git(remote, "commit", "-am", "Update fixture")
    module = SimpleNamespace(
        installation_lock=nullcontext,
        load=lambda **kw: {},
        Rejected=dev.Rejected,
        prepare_demo_update=Mock(side_effect=dev.Rejected("unsettled work")),
    )
    monkeypatch.setattr(bootstrap, "launcher", lambda source: module)
    with pytest.raises(bootstrap.SetupError, match="unsettled"):
        bootstrap.update(directory, source, record)
    assert (directory / "installation.json").read_bytes() == original
    assert (source / "readme.txt").read_text() == "initial\n"


def test_subprocess_errors_redact_output(bootstrap, monkeypatch, capsys):
    monkeypatch.setattr(
        subprocess,
        "run",
        lambda *a, **kw: SimpleNamespace(
            returncode=1,
            stdout="secret-private",
            stderr="secret-token",
        ),
    )
    with pytest.raises(bootstrap.SetupError) as error:
        bootstrap.execute("git", "fetch")
    assert "secret" not in str(error.value)


def test_prerequisites_windows_and_mac_guidance(bootstrap, monkeypatch):
    monkeypatch.setattr(sys, "version_info", (3, 14))
    with pytest.raises(bootstrap.SetupError, match="Windows.*macOS"):
        bootstrap.prerequisites()


def fake_docker(bootstrap, monkeypatch, compose_version):
    monkeypatch.setattr(sys, "version_info", (3, 11, 0))
    monkeypatch.setattr(bootstrap.shutil, "which", lambda binary: binary)
    replies = {"info": "linux", "compose": compose_version}
    monkeypatch.setattr(
        bootstrap, "execute", lambda *command: replies.get(command[1], "git version 2")
    )


@pytest.mark.parametrize("version", ["2.39.1", "v2.40.0", "5.6.1", "v10.0.0"])
def test_compose_v2_or_newer_is_accepted(bootstrap, monkeypatch, version):
    fake_docker(bootstrap, monkeypatch, version)
    bootstrap.prerequisites()


@pytest.mark.parametrize("version", ["1.29.2", "", "unknown"])
def test_compose_older_or_unparseable_is_refused(bootstrap, monkeypatch, version):
    fake_docker(bootstrap, monkeypatch, version)
    with pytest.raises(bootstrap.SetupError, match="v2 or newer"):
        bootstrap.prerequisites()


@pytest.mark.parametrize("value", ["0", "65536", "x", "-1"])
def test_invalid_ports(bootstrap, value):
    with pytest.raises(SystemExit):
        arguments(bootstrap, Path("unused"), "--web-port", value)


def test_redirects_are_never_followed(bootstrap):
    assert (
        bootstrap.NoRedirect().redirect_request(None, None, 302, "", {}, "https://example.org")
        is None
    )


def test_marker_corruption_never_reinitializes(bootstrap, tmp_path):
    (tmp_path / "installation.json").write_text('{"version":999}')
    with pytest.raises(bootstrap.SetupError, match="automatic adoption/recreation"):
        bootstrap.read(tmp_path)
    assert json.loads((tmp_path / "installation.json").read_text()) == {"version": 999}


@pytest.mark.skipif(os.name != "posix", reason="POSIX symlink contract")
def test_linked_state_rejected(bootstrap, tmp_path):
    target = tmp_path / "target"
    target.mkdir()
    link = tmp_path / "link"
    link.symlink_to(target, target_is_directory=True)
    with pytest.raises(bootstrap.SetupError, match="symbolic"):
        bootstrap.validate_paths(link)
