"""Corpus reproducibility admission; no semantic score or live model calls."""

import json
from pathlib import Path

import pytest

from pib.evaluation.world import WorldCorpus, inspect_corpus


def test_development_longitudinal_manifest_and_temporal_source_material():
    report = inspect_corpus(Path.cwd())
    assert report["cases"] == 12 and report["provider_calls"] == 0
    corpus = WorldCorpus.model_validate_json(
        Path("evals/world/development/longitudinal-v0.1.json").read_bytes()
    )
    assert all(len(x.occurrences) >= 2 and x.semantic_expectations for x in corpus.cases)
    # Preserve challenges in raw input: old events discovered later, repeated origin,
    # source correction, unavailable evidence, privacy and concurrent proposals.
    passages = " ".join(x.passage for c in corpus.cases for x in c.occurrences)
    assert "transcription error" in passages and "common origin" in passages
    assert any(x.source_published_at < x.observed_at for c in corpus.cases for x in c.occurrences)
    assert any(x.boundary == "ORGANIZATION_PRIVATE" for c in corpus.cases for x in c.occurrences)


def test_digest_failure_does_not_relabel_modified_corpus_as_admitted(tmp_path):
    destination = tmp_path / "evals/world/development"
    destination.mkdir(parents=True)
    manifest = json.loads(Path("evals/world/manifest.json").read_text())
    (destination.parent / "manifest.json").write_text(json.dumps(manifest))
    (destination / "longitudinal-v0.1.json").write_text("{}")
    with pytest.raises(ValueError, match="digest mismatch"):
        inspect_corpus(tmp_path)
