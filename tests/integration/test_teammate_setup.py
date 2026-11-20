"""Opt-in fresh Git/Docker demo lifecycle; never invokes a model/source provider.

PIB_TEST_TEAMMATE_SETUP=1 requires a developer-owned Docker Linux engine. Every
resource comes from a fresh temporary checkout. The existing installation is
never adopted. Volumes/evidence are retained; only owned containers are stopped.
"""

import importlib.util
import io
import json
import os
import shutil
import subprocess
import zipfile
from pathlib import Path

import httpx
import pytest

ROOT = Path(__file__).resolve().parents[2]
pytestmark = pytest.mark.skipif(
    os.environ.get("PIB_TEST_TEAMMATE_SETUP") != "1",
    reason="Explicit fresh, unpaid teammate Docker setup witness required",
)


def load():
    spec = importlib.util.spec_from_file_location("teammate_bootstrap", ROOT / "pib-local.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def fixture_repository(destination, bootstrap):
    # Include application/build sources only, never private stores or eval corpora.
    paths = [
        "dev.py",
        "Dockerfile",
        "compose.yaml",
        "compose.credentials.yaml",
        ".env.example",
        "pyproject.toml",
        "requirements-runtime.lock",
        ".dockerignore",
        ".gitignore",
        "src",
        "migrations",
        "infra/dapr",
        "infra/postgres",
        "web",
    ]
    archive = subprocess.check_output(
        ["git", "archive", "--format=zip", "HEAD", "--", *paths], cwd=ROOT
    )
    with zipfile.ZipFile(io.BytesIO(archive)) as source:
        source.extractall(destination)
    changed = subprocess.check_output(
        ["git", "diff", "--name-only", "--", *paths], cwd=ROOT, text=True
    )
    for name in [*changed.splitlines(), "pib-local.py"]:
        target = destination / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, target)
    bootstrap.execute("git", "init", "--initial-branch=main", str(destination))
    for key, value in (
        ("user.name", "Unpaid setup witness"),
        ("user.email", "test@example.invalid"),
        ("core.autocrlf", "false"),
    ):
        bootstrap.git(destination, "config", key, value)
    bootstrap.git(destination, "add", ".")
    bootstrap.git(destination, "commit", "-m", "Current source setup witness")


def retained_snapshot(module, state):
    # Return hashes and accounting counters only; no credentials or records leave Docker.
    probe = """
import hashlib, json
from pathlib import Path
result = {str(p): hashlib.sha256(p.read_bytes()).hexdigest()
          for root in ('/demo', '/source-policy-witness', '/provider-credentials', '/provider-key')
          for p in Path(root).rglob('*') if p.is_file()}
ledger = json.loads(Path('/demo/accounting/model-ledger.json').read_text())
assert not ledger['calls'], 'Setup dispatched a model operation'
print(json.dumps(result, sort_keys=True))
"""
    result = module.docker(
        "run",
        "--rm",
        "--network",
        "none",
        "--user",
        "0:0",
        "--entrypoint",
        "python",
        *[
            argument
            for volume, target in (
                ("demo-state", "/demo"),
                ("demo-source-policy", "/source-policy-witness"),
                ("provider-credentials", "/provider-credentials"),
                ("provider-key", "/provider-key"),
            )
            for argument in (
                "--mount",
                f"type=volume,source={state['project']}-{volume},target={target},readonly",
            )
        ],
        state["project"] + "-runtime:local",
        "-c",
        probe,
        capture=True,
    )
    return json.loads(result)


def test_fresh_setup_repeated_setup_stop_start_doctor_and_update(tmp_path, monkeypatch):
    bootstrap = load()
    repository = tmp_path / "fixture repository"
    fixture_repository(repository, bootstrap)
    monkeypatch.setattr(bootstrap, "REPOSITORY", str(repository))
    directory = tmp_path / "managed demo"
    # Non-default fixed ports make a collision a refusal, never a stolen installation.
    options = ["--directory", str(directory)]
    setup = ["setup", *options, "--web-port", "15184", "--api-port", "18184", "--no-open"]
    module = state = None
    try:
        assert bootstrap.main(setup) == 0
        record = bootstrap.read(directory)
        assert record["branch"] == "main" and record["revision"] == record["built_revision"]
        source = directory / "source"
        module = bootstrap.launcher(source)
        state = module.load(create=False)
        assert state["demo"] and state["providers"] == "live"
        with httpx.Client(base_url="http://127.0.0.1:18184", trust_env=False) as client:

            def login():
                response = client.post(
                    "/auth/local/login", json={"emailId": "setup-test@example.test"}
                )
                assert response.status_code == 200
                return {"Authorization": "Bearer " + response.json()["accessToken"]}

            headers = login()
            status = client.get("/api/v1/admin/providers/openai/credential", headers=headers).json()
            response = client.put(
                "/api/v1/admin/providers/openai/credential",
                headers=headers,
                json={
                    "expected_revision": status["revision"],
                    "credential": "synthetic-setup-no-dispatch",
                },
            )
            assert response.status_code == 200
            view = client.get("/api/v1/knowledge", headers=headers).json()
            assert not view["controls"]["learning_enabled"]
            response = client.post(
                "/api/v1/knowledge/controls",
                headers=headers,
                json={
                    "expected_generation": view["generation"],
                    "idempotency_key": "setup-witness-consent",
                    "learning_enabled": True,
                    "personalization_enabled": False,
                },
            )
            assert response.status_code == 200
            before = retained_snapshot(module, state)
            assert bootstrap.main(setup) == 0
            assert bootstrap.main(["doctor", *options]) == 0
            assert retained_snapshot(module, state) == before
            assert bootstrap.main(["stop", *options]) == 0
            assert bootstrap.main(["start", *options, "--no-open"]) == 0
            assert retained_snapshot(module, state) == before
            assert client.get("/api/v1/knowledge", headers=login()).json()["controls"][
                "learning_enabled"
            ]
            # A real new Git revision forces rebuild; original authority remains byte-exact.
            (repository / "setup-witness.txt").write_text("new source revision\n")
            bootstrap.git(repository, "add", "setup-witness.txt")
            bootstrap.git(repository, "commit", "-m", "Source-only update witness")
            assert bootstrap.main(["update", *options, "--no-open"]) == 0
            assert bootstrap.read(directory)["revision"] != record["revision"]
            assert retained_snapshot(module, state) == before
    finally:
        if module and state:
            with module.installation_lock():
                module.compose(state, "down")
