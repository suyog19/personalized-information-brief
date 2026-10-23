"""Process barriers reproduce stale reset/live-up interleavings without Docker."""

import importlib.util
import json
import multiprocessing
import os
import sys
from contextlib import nullcontext
from pathlib import Path
from unittest.mock import patch

import pytest

import dev


def worker(directory, command, reached, resume, results, failure=None, unlocked=False):
    # Optional exact baseline source for the documented before/after reproduction.
    source = os.environ.get("PIB_LAUNCHER_REPRO_SOURCE")
    launcher = dev
    if source:
        spec = importlib.util.spec_from_file_location("baseline_dev", source)
        launcher = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(launcher)
    launcher.ROOT = dev.ROOT
    launcher.STATE = Path(directory)
    launcher.shutil.which = lambda name: "docker"
    sys.argv = ["dev.py", *command]
    launcher.check_resources = lambda *a, **kw: None

    def pause():
        reached.set()
        if not resume.wait(15):
            raise RuntimeError("Test barrier timed out")

    def confirm(prompt):
        pause()
        if failure == "interrupt":
            raise KeyboardInterrupt
        return "RESET " + launcher.project_name()

    def docker(*args, **kwargs):
        if args[0] == "info":
            return "linux"
        if args[:2] == ("volume", "rm"):
            results.put("deleted")
            if failure == "docker":
                raise launcher.Rejected("test Docker failure")
        return ""

    def compose(state, *args, **kwargs):
        if args[0] == "config":
            return '{"services": {}}'
        return ""

    def status(state):
        # Actual up has persisted the live fence; hold until the competing reset exits.
        pause()
        if failure == "interrupt":
            raise KeyboardInterrupt
        if failure == "docker":
            raise launcher.Rejected("test Docker failure")

    launcher.docker, launcher.compose, launcher.status = docker, compose, status
    launcher.environment = lambda *a, **kw: {}
    if hasattr(launcher, "check_live_access"):
        launcher.check_live_access = lambda *a: None
    with patch("builtins.input", confirm):
        with (
            patch.object(launcher, "installation_lock", nullcontext, create=True)
            if unlocked
            else nullcontext()
        ):
            results.put(launcher.main())


def state(directory):
    value = dict(
        version=1,
        root=str(dev.ROOT),
        project=dev.project_name(),
        owner="a" * 32,
        password="b" * 64,
        provision="ready",
        iam="synthetic",
        providers="simulated",
    )
    Path(directory, "state.json").write_text(json.dumps(value))
    Path(directory, "compose.json").write_text("{}")


def run_interleaving(tmp_path, first, second, failure=None, unlocked=False):
    state(tmp_path)
    context = multiprocessing.get_context("spawn")
    reached, resume = context.Event(), context.Event()
    results = context.Queue()
    holder = context.Process(
        target=worker, args=(str(tmp_path), first, reached, resume, results, failure, unlocked)
    )
    competitor_reached = context.Event()
    competitor_resume = context.Event()
    competitor_resume.set()
    competitor = context.Process(
        target=worker,
        args=(
            str(tmp_path),
            second,
            competitor_reached,
            competitor_resume,
            results,
            None,
            unlocked,
        ),
    )
    holder.start()
    try:
        assert reached.wait(15), "Holder never reached deterministic barrier"
        competitor.start()
        competitor.join(5)
        # Competitor up reaches status only in the broken/unlocked case.
        if competitor.is_alive():
            competitor.terminate()
            competitor.join(5)
            competing_result = "entered"
        else:
            assert competitor.exitcode == 0
            competing_result = results.get(timeout=5)
        resume.set()
        holder.join(10)
        assert holder.exitcode == 0
        remaining = []
        while True:
            item = results.get(timeout=5)
            remaining.append(item)
            if isinstance(item, int):
                break
        return competing_result, remaining
    finally:
        resume.set()
        for process in (holder, competitor):
            if process.pid and process.is_alive():
                process.terminate()
                process.join(5)


LIVE = [
    "up",
    "--platform-iam",
    "--live-providers",
    "--research-config",
    __file__,
    "--ledger",
    __file__,
]


def test_original_race_is_reproducible_without_lock(tmp_path):
    competing, result = run_interleaving(tmp_path, ["reset-data"], LIVE, unlocked=True)
    assert competing == 0
    assert "deleted" in result  # Reset destroyed storage after live selection was persisted.
    assert not (tmp_path / "state.json").exists()


@pytest.mark.parametrize("first,second", [(["reset-data"], LIVE), (LIVE, ["reset-data"])])
@pytest.mark.parametrize("failure", [None, "interrupt", "docker"])
def test_lock_excludes_competing_up_reset_through_completion(tmp_path, first, second, failure):
    competing, result = run_interleaving(tmp_path, first, second, failure)
    assert competing == 1  # Must reject BEFORE reading state or doing Docker work.
    assert result[-1] == {None: 0, "interrupt": 130, "docker": 1}[failure]
    if first == LIVE:
        assert "deleted" not in result
        assert json.loads((tmp_path / "state.json").read_text())["live_selected"]
    # Includes exception handling: a new process/context can acquire after return.
    original = dev.STATE
    dev.STATE = tmp_path
    try:
        with dev.installation_lock():
            assert (tmp_path / "operation.lock").exists()
    finally:
        dev.STATE = original


def hold_lock(directory, ready, resume):
    dev.STATE = Path(directory)
    with dev.installation_lock():
        ready.set()
        resume.wait(30)


def test_os_releases_lock_after_process_termination(tmp_path, monkeypatch):
    context = multiprocessing.get_context("spawn")
    ready, resume = context.Event(), context.Event()
    process = context.Process(target=hold_lock, args=(str(tmp_path), ready, resume))
    process.start()
    try:
        assert ready.wait(15)
        monkeypatch.setattr(dev, "STATE", tmp_path)
        with pytest.raises(dev.Rejected, match="busy"):
            with dev.installation_lock():
                pytest.fail("Lock admitted competing operation")
        process.terminate()
        process.join(5)
        with dev.installation_lock():
            pass
    finally:
        if process.is_alive():
            process.terminate()
            process.join(5)
