"""Deterministic coverage/seed plumbing; real-model evidence lives under evals."""

from pib.agents.intent_formation.models import WorkingIntent
from pib.evaluation.corpus import Partition, load_corpus
from scripts.run_semantic_cleanliness import CORPUS, seed


def test_frozen_supplement_has_distinct_partition_coverage():
    dev = load_corpus(CORPUS)
    val = load_corpus(CORPUS, Partition.VALIDATION)
    assert len(dev) == len(val) == 6
    assert {s.interaction_type for s in dev} == {s.interaction_type for s in val}
    assert not {s.scenario_id for s in dev}.intersection(s.scenario_id for s in val)
    assert all(s.partition == Partition.DEVELOPMENT for s in dev)
    assert all(s.partition == Partition.VALIDATION for s in val)
    assert all(s.prior_conversation and s.acceptable_outcomes for s in dev + val)


def test_review_probe_mutates_only_value_representation_and_remains_schema_valid():
    fields = (
        "goal",
        "subjects/0",
        "geography",
        "temporal_scope",
        "lifecycle_basis",
        "cadence",
        "delivery",
        "requirements/0/meaning",
        "requirements/0/condition",
        "source_requirements/0/meaning",
    )
    for field in fields:
        text, clean = seed(field, contaminated=False)
        contaminated_text, contaminated = seed(field)
        assert text == contaminated_text
        WorkingIntent.model_validate(contaminated)
        parent = contaminated
        clean_parent = clean
        for segment in field.split("/"):
            parent = parent[int(segment)] if isinstance(parent, list) else parent[segment]
            clean_parent = (
                clean_parent[int(segment)]
                if isinstance(clean_parent, list)
                else clean_parent[segment]
            )
        assert parent["text"] != clean_parent["text"]
        assert parent["authority"] == clean_parent["authority"]
        assert parent["evidence_refs"] == clean_parent["evidence_refs"]
        parent["text"] = clean_parent["text"]
        assert contaminated == clean
