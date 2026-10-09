"""Build an sdist and its wheel, then load resources outside the checkout."""

import importlib.util
import json
import os
import subprocess
import sys
import tarfile
from pathlib import Path

import pytest

from tests.unit.test_prompt_management import PACKAGES


@pytest.mark.skipif(importlib.util.find_spec("build") is None, reason="dev build extra required")
def test_sdist_wheel_and_installed_prompt_resources(tmp_path):
    root = Path(__file__).resolve().parents[2]
    distribution = tmp_path / "dist"
    subprocess.run(
        [sys.executable, "-m", "build", "--outdir", str(distribution)],
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
    )
    installed = tmp_path / "installed"
    wheel = next(distribution.glob("*.whl"))
    subprocess.run(
        [
            sys.executable,
            "-m",
            "pip",
            "install",
            "--no-deps",
            "--target",
            str(installed),
            str(wheel),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    resources = []
    for package in PACKAGES:
        folder = root / "src" / Path(*package.split("."))
        resources.extend(path.relative_to(root).as_posix() for path in folder.glob("*.txt"))
        resources.append((folder / "prompt-manifest.json").relative_to(root).as_posix())
    with tarfile.open(next(distribution.glob("*.tar.gz"))) as archive:
        names = {"/".join(name.split("/")[1:]) for name in archive.getnames()}
        assert set(resources) <= names
    # -I ignores source PYTHONPATH/editable injection from the caller; installed
    # target takes precedence and each resource package's physical path is checked.
    script = """
import json, sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from importlib import import_module
from importlib.resources import files
from pib.core.prompt_assets import load_instructions
from pib.core.semantic_contract import text_digest
from pib.agents.intent_formation.prompt_assets import load_prompt
from pib.evaluation.graders.semantic import load_grader_prompt
from pib.evaluation.models import rubric_text
for package in json.loads(sys.argv[2]):
    assert Path(import_module(package).__file__).is_relative_to(Path(sys.argv[1]))
    manifest = json.loads(files(package).joinpath('prompt-manifest.json').read_text())
    for identity, versions in manifest.items():
        for version, entry in versions.items():
            assert text_digest(load_instructions(package, identity, version)) == entry['sha256']
expected = json.loads(sys.argv[3])
assert text_digest(load_prompt('formation')) == expected['formation-composed']
assert text_digest(load_prompt('fidelity')) == expected['fidelity-composed']
assert text_digest(load_grader_prompt()) == expected['grader-composed']
assert text_digest(rubric_text()) == expected['rubric-composed']
print('Installed historical resources and active compositions verified')
"""
    baseline = json.loads((root / "tests/fixtures/prompt-management-baseline.json").read_text())
    result = subprocess.run(
        [
            sys.executable,
            "-I",
            "-c",
            script,
            str(installed),
            json.dumps(PACKAGES),
            json.dumps(baseline["sha256"]),
        ],
        cwd=tmp_path,
        env={**os.environ, "PYTHONPATH": ""},
        check=True,
        capture_output=True,
        text=True,
    )
    assert "Installed historical resources" in result.stdout
