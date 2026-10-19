"""Preserved study freezes must refuse changed executable research instructions."""

import asyncio
import hashlib
import json

import pytest


def assert_historical_freeze(study):
    digests = {
        "calibration-manifest-v0.1.json": (
            "954e28a3bdfe16c43f5895a225bb37da8a36b0be2d1467849a348d182b56b6be"
        ),
        "calibration-manifest-v0.2.json": (
            "a1ce14b1555d0fc95474a28b5d10fc60694d3034557f90e2b81f26f62a8c6dbc"
        ),
        "research-recovery-manifest-v0.1.json": (
            "445f450440ed1b302a2a44f5c8b6032b62b28d54fe8535c53d0eae5e5e664aec"
        ),
    }
    assert hashlib.sha256(study.MANIFEST.read_bytes()).hexdigest() == digests[study.MANIFEST.name]
    recorded = json.loads(study.MANIFEST.read_text(encoding="utf-8"))
    active = study.frozen_inputs()
    # C6 adds versioned child-only execution and inclusive model admission. The
    # archived approval is deliberately stale; semantic inputs remain exact and
    # the real paid entry must still refuse it before any external setup.
    assert recorded == {**active, "execution_files": recorded["execution_files"]}
    assert set(recorded["execution_files"]) == set(active["execution_files"])
    assert {
        path
        for path, digest in recorded["execution_files"].items()
        if active["execution_files"][path] != digest
    } == {
        "src/pib/agents/research/skills.py",  # Pre-existing versioned author skill drift.
        "src/pib/agents/research/agent.py",
        "src/pib/core/research_review.py",
        "src/pib/adapters/model/local_acceptance_budget.py",
    }
    # This is the actual dispatch entry, before IAM, provider or financial setup.
    with pytest.raises(ValueError, match="Frozen corpus/prompt/schema differs; no dispatch"):
        asyncio.run(study.execute("preflight"))
