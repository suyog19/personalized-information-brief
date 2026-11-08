"""Actual source inventory checks; mutable/unreviewed inputs cannot widen handoff."""

import hashlib
import importlib.util
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[2]


def module():
    path = ROOT / "infra/cloud/pib-dev/populated_handoff.py"
    spec = importlib.util.spec_from_file_location("handoff_source_checks", path)
    assert spec and spec.loader
    value = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(path.parent))
    try:
        spec.loader.exec_module(value)
    finally:
        sys.path.pop(0)
    return value


@pytest.fixture
def sources(tmp_path, monkeypatch):
    helper = module()
    monkeypatch.setattr(helper, "RELEASES", tmp_path / "releases")
    args = SimpleNamespace(
        previous_tag="a" * 40, tag="b" * 40, source_manifest=tmp_path / "inventory.json"
    )
    values = {}
    for tag in (args.previous_tag, args.tag):
        source = helper.RELEASES / tag
        path = source / "src/pib/runtime/model.py"
        path.parent.mkdir(parents=True)
        path.write_bytes(b"unchanged financial code")
        values[tag] = {"src/pib/runtime/model.py": hashlib.sha256(path.read_bytes()).hexdigest()}

    def save():
        raw = json.dumps(values, sort_keys=True).encode()
        args.source_manifest.write_bytes(raw)
        args.source_manifest_sha256 = hashlib.sha256(raw).hexdigest()

    save()
    return helper, args, values, save


def test_complete_pinned_inventory_matches_real_files(sources):
    helper, args, _, _ = sources
    assert helper.verify_sources(args) == args.source_manifest_sha256


def test_changed_working_copy_or_extra_file_is_rejected(sources):
    helper, args, _, _ = sources
    path = helper.RELEASES / args.tag / "unreviewed.txt"
    path.write_text("extra")
    with pytest.raises(ValueError, match="differs"):
        helper.verify_sources(args)


def test_inventory_cannot_authorize_changed_financial_code(sources):
    helper, args, values, save = sources
    path = helper.RELEASES / args.tag / "src/pib/runtime/model.py"
    path.write_bytes(b"changed financial code")
    values[args.tag]["src/pib/runtime/model.py"] = hashlib.sha256(path.read_bytes()).hexdigest()
    save()
    with pytest.raises(ValueError, match="exceeds"):
        helper.verify_sources(args)


def test_generated_bytecode_is_not_an_executable_source_input(sources):
    helper, args, _, _ = sources
    path = (
        helper.RELEASES
        / args.previous_tag
        / "infra/cloud/pib-dev/__pycache__/cloudctl.cpython-311.pyc"
    )
    path.parent.mkdir(parents=True)
    path.write_bytes(b"generated historical cache")
    assert helper.verify_sources(args) == args.source_manifest_sha256


def test_inventory_digest_and_exact_commit_are_mandatory(sources):
    helper, args, _, _ = sources
    args.source_manifest_sha256 = "0" * 64
    with pytest.raises(ValueError, match="digest"):
        helper.verify_sources(args)


def test_retained_image_identity_cannot_follow_a_retargeted_tag():
    helper = module()
    retained = {
        "source_tag": "a" * 40,
        "images": {"runtime": "sha256:retained"},
        "live_authority_sha256": "c" * 64,
    }
    operator = SimpleNamespace(
        release_identity=lambda *a, **k: {
            "source_tag": "a" * 40,
            "images": {"runtime": "sha256:retargeted"},
        },
        live_authority_digest=lambda *a: "c" * 64,
    )
    args = SimpleNamespace(
        workload=True,
        private_auth=True,
        live=True,
        public=True,
        filesystem_uuid="test",
        root=Path("/test"),
    )
    with pytest.raises(ValueError, match="inventory changed"):
        helper.verify_inventory(operator, retained, args)
