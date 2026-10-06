import json
import subprocess
import sys
from pathlib import Path

import pytest

from pib.evaluation.corpus import Partition, load_corpus

CORPUS = Path("evals/intent-formation/corpus-v0.1/scenarios-v0.1.jsonl")


def test_frozen_development_partition_loads_all_34():
    scenarios = load_corpus(CORPUS)
    assert len(scenarios) == 34
    assert all(s.partition == Partition.DEVELOPMENT for s in scenarios)


def test_holdout_requires_opt_in_before_opening_file(tmp_path):
    with pytest.raises(ValueError, match="milestone"):
        load_corpus(tmp_path / "does-not-exist", Partition.HOLDOUT)


def test_other_partition_is_not_materialized(tmp_path):
    # Synthetic HOLDOUT envelope intentionally lacks Scenario fields.
    dev = load_corpus(CORPUS)[0].model_dump(mode="json")
    path = tmp_path / "corpus.jsonl"
    path.write_text(
        json.dumps({"partition": "HOLDOUT", "secret": "unexposed"}) + "\n" + json.dumps(dev) + "\n",
        encoding="utf-8",
    )
    assert len(load_corpus(path)) == 1


def test_synthetic_holdout_can_be_selected_with_explicit_opt_in(tmp_path):
    synthetic = load_corpus(CORPUS)[0].model_dump(mode="json")
    synthetic.update(partition="HOLDOUT", scenario_id="synthetic")
    path = tmp_path / "corpus.jsonl"
    path.write_text(json.dumps(synthetic), encoding="utf-8")
    assert load_corpus(path, Partition.HOLDOUT, allow_holdout=True)[0].scenario_id == "synthetic"


def test_invalid_selected_row_error_does_not_dump_content(tmp_path):
    path = tmp_path / "corpus.jsonl"
    path.write_text(
        json.dumps({"partition": "DEVELOPMENT", "input": "private-text"}), encoding="utf-8"
    )
    with pytest.raises(ValueError) as caught:
        load_corpus(path)
    assert str(caught.value) == "Invalid corpus row at line 1"
    assert caught.value.__cause__ is None


def test_duplicate_scenario_and_empty_partition_fail(tmp_path):
    dev = load_corpus(CORPUS)[0].model_dump_json()
    path = tmp_path / "corpus.jsonl"
    path.write_text(dev + "\n" + dev + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="line 2"):
        load_corpus(path)
    with pytest.raises(ValueError, match="No scenarios"):
        load_corpus(path, Partition.VALIDATION)


def test_inspection_cli_reports_count_and_no_semantic_result():
    result = subprocess.run(
        [sys.executable, "-m", "pib.evaluation", "inspect-corpus"],
        capture_output=True,
        text=True,
        check=True,
    )
    assert json.loads(result.stdout) == {"partition": "DEVELOPMENT", "scenario_count": 34}
