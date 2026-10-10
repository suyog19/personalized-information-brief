"""Fixture integrity against recorded real calls; no semantic-quality inference."""

import json
from pathlib import Path

import pytest

from pib.runtime.policy import fingerprint
from scripts.review_research_quality_cases import build_fixtures


def test_versioned_review_fixtures_reproduce_exact_evaluated_artifacts():
    evidence = json.loads(
        Path("docs/development/research-quality-evidence-2026-10-09.json").read_text(
            encoding="utf-8"
        )
    )
    cases = evidence["review_experiments"][0]["cases"]
    partial = next(c["payload"] for c in cases if c["case"] == "truthful_partial")
    original = next(c["payload"] for c in cases if c["case"] == "internal_qualification_conflict")

    def source(payload):
        return {
            "canonical_intent_semantics": payload["trusted_canonical_intent"]["semantic_payload"],
            "sources": payload["untrusted_observations"],
            "publication": payload["untrusted_publication"],
        }

    for revision, experiment in zip(("v0.1", "v0.2"), evidence["review_experiments"], strict=True):
        built = build_fixtures(source(partial), source(original), revision)
        assert len(built) == len(experiment["cases"])
        for (name, payload, expected, prompt), recorded in zip(
            built, experiment["cases"], strict=True
        ):
            assert (name, expected, prompt) == (
                recorded["case"],
                recorded["expected_approval"],
                recorded["revision"],
            )
            assert payload == recorded["payload"]
            assert payload["publication_sha256"] == fingerprint(payload["untrusted_publication"])
    with pytest.raises(ValueError, match="Unsupported"):
        build_fixtures(source(partial), source(original), "v0.3")
