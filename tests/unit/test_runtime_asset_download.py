"""Exercise the actual TEST shell downloader with deterministic, network-free tools."""

import hashlib
import json
import os
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts/download_runtime_asset.sh"
ASSET = "daprd_linux_amd64.tar.gz"
DIRECT = "https://github.com/dapr/dapr/releases/download/v1.18.4/"
API = "https://api.github.com/repos/dapr/dapr/releases"
pytestmark = pytest.mark.skipif(
    os.name == "nt", reason="Linux TEST shell; also run in isolated Docker"
)


def metadata():
    return {
        "tag_name": "v1.18.4",
        "draft": False,
        "prerelease": False,
        "assets": [{"id": 123, "name": ASSET, "url": API + "/assets/123"}],
    }


@pytest.fixture
def harness(tmp_path, monkeypatch):
    tools = tmp_path / "bin"
    tools.mkdir()
    fake_curl = tools / "curl"
    fake_curl.write_text("""#!/usr/bin/env python3
import json, os, pathlib, sys
args = sys.argv[1:]
url = next(a for a in args if a.startswith('https://'))
with open(os.environ['ASSET_CALLS'], 'a') as calls:
    calls.write(url + '\\n')
response = json.loads(pathlib.Path(os.environ['ASSET_FIXTURE']).read_text()).get(url)
if response is None:
    sys.exit(22)
pathlib.Path(args[args.index('-o') + 1]).write_text(response)
""")
    fake_curl.chmod(0o755)
    fake_tar = tools / "tar"
    fake_tar.write_text('#!/bin/sh\nprintf extracted > "$ASSET_EXTRACTED"\n')
    fake_tar.chmod(0o755)
    monkeypatch.setenv("PATH", str(tools) + os.pathsep + os.environ["PATH"])
    monkeypatch.setenv("ASSET_CALLS", str(tmp_path / "calls"))
    monkeypatch.setenv("ASSET_FIXTURE", str(tmp_path / "fixture.json"))
    monkeypatch.setenv("ASSET_EXTRACTED", str(tmp_path / "extracted"))

    def exercise(responses, *, asset=ASSET, block=None):
        (tmp_path / "fixture.json").write_text(json.dumps(responses))
        command = ["bash", str(SCRIPT), asset, str(tmp_path / asset)]
        if block is not None:
            command = ["bash", "-euc", block]
        result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
        calls = (
            (tmp_path / "calls").read_text().splitlines() if (tmp_path / "calls").exists() else []
        )
        return result, calls

    return tmp_path, exercise


def test_direct_acquisition_does_not_add_api_dependency(harness):
    directory, exercise = harness
    result, calls = exercise({DIRECT + ASSET: "direct bytes"})
    assert result.returncode == 0 and calls == [DIRECT + ASSET]
    assert (directory / ASSET).read_text() == "direct bytes"


def test_failed_acquisition_uses_only_exact_official_pinned_asset(harness):
    directory, exercise = harness
    result, calls = exercise(
        {API + "/tags/v1.18.4": json.dumps(metadata()), API + "/assets/123": "api bytes"}
    )
    assert result.returncode == 0
    assert calls == [DIRECT + ASSET, API + "/tags/v1.18.4", API + "/assets/123"]
    assert (directory / ASSET).read_text() == "api bytes"


@pytest.mark.parametrize(
    "defect", ["tag", "draft", "prerelease", "missing", "duplicate", "origin", "identity"]
)
def test_unexpected_release_or_asset_fails_closed(harness, defect):
    _, exercise = harness
    value = metadata()
    if defect == "tag":
        value["tag_name"] = "v9.9.9"
    elif defect in {"draft", "prerelease"}:
        value[defect] = True
    elif defect == "missing":
        value["assets"] = []
    elif defect == "duplicate":
        value["assets"] *= 2
    elif defect == "origin":
        value["assets"][0]["url"] = "https://untrusted.example/asset"
    else:
        value["assets"][0]["id"] = True
    result, calls = exercise({API + "/tags/v1.18.4": json.dumps(value)})
    assert result.returncode != 0
    assert calls == [DIRECT + ASSET, API + "/tags/v1.18.4"]


@pytest.mark.parametrize("metadata_available", [False, True])
def test_unavailable_official_transport_does_not_claim_success(harness, metadata_available):
    _, exercise = harness
    responses = {API + "/tags/v1.18.4": json.dumps(metadata())} if metadata_available else {}
    result, _ = exercise(responses)
    assert result.returncode != 0


def test_unknown_asset_name_never_requests_a_url(harness):
    _, exercise = harness
    result, calls = exercise({}, asset="unexpected-file")
    assert result.returncode != 0 and calls == []


@pytest.mark.parametrize("matching", [True, False])
def test_actual_bootstrap_verifies_checksum_before_extracting_and_never_falls_back_on_mismatch(
    harness, matching
):
    directory, exercise = harness
    body = "synthetic TEST runtime bytes"
    checksum = hashlib.sha256(body.encode()).hexdigest() if matching else "0" * 64
    script = (ROOT / "scripts/start_runtime_tests.sh").read_text()
    block = script.split("for binary in daprd placement scheduler; do\n", 1)[1].split("\ndone", 1)[
        0
    ]
    block = "binary=daprd\n" + block.replace("/tmp/pib-dapr", str(directory))
    result, calls = exercise(
        {DIRECT + ASSET: body, DIRECT + ASSET + ".sha256": checksum + " *" + ASSET + "\n"},
        block=block,
    )
    assert (result.returncode == 0) is matching
    assert (directory / "extracted").exists() is matching
    assert calls == [DIRECT + ASSET, DIRECT + ASSET + ".sha256"]
