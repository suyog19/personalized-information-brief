"""Generic corpus/outcome plumbing; real model runs provide semantic evidence."""

import asyncio
import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator
from pydantic import ValidationError
from test_evaluator import FakeAgentModel, fixture_result, replace_grade, synthetic_grades

from pib.agents.intent_formation.models import AgentStep
from pib.bootstrap.settings import Settings
from pib.evaluation.classification import classify
from pib.evaluation.corpus import Partition, Scenario, load_corpus
from pib.evaluation.graders.deterministic import deterministic_checks
from pib.evaluation.harness import execute, run, select_scenarios
from pib.evaluation.metrics import aggregate
from pib.evaluation.models import Criterion
from pib.evaluation.semantic_smoke import scenario_input

CORPUS = Path("evals/intent-formation/corpus-v0.2/scenarios-v0.2.jsonl")


def synthetic(*outcomes, policy=()):
    raw = load_corpus(Settings().corpus_path)[0].model_dump(mode="json")
    raw.update(
        corpus_version="v0.2",
        input="Find a particular handmade desk under a strict budget.",
        expected_terminal_class=None,
        expected_clarification=None,
        acceptable_outcomes=[
            dict(
                terminal_class=t,
                clarification=c,
                semantic_conditions=[condition],
                require_skip=skip,
            )
            for t, c, condition, skip in outcomes
        ],
        policy={"consequence_confirmation_rules": policy},
    )
    return Scenario.model_validate(raw)


PROPOSE = (
    "PROPOSAL_READY",
    "NONE",
    "Preserve compatible requirements without guessing feasibility",
    False,
)
OPTIONAL = (
    "NEEDS_USER_INPUT",
    "OPTIONAL_HIGH_VALUE",
    "Ask one nonblocking high-value question",
    True,
)


def checks_for(scenario, action, *, skip=False, mode="OPEN"):
    _, record = fixture_result()
    record["agent_step"]["decision"] = {
        "action": action,
        "request": {
            "target": "scope",
            "reason": "material scope",
            "question": "Which scope?",
            "allow_skip": skip,
            "response_mode": mode,
        },
    }
    if action == "REQUEST_USER_INPUT":
        AgentStep.model_validate(record["agent_step"])
    return {c.criterion: c for c in deterministic_checks(scenario, record)}


def test_v02_schema_and_mechanical_migration_without_holdout_materialization():
    schema = json.loads(CORPUS.with_name("scenario-v0.2.schema.json").read_text())
    validator = Draft202012Validator(schema)
    dev = load_corpus(CORPUS)
    validation = load_corpus(CORPUS, Partition.VALIDATION)
    assert len(dev) == 35 and len(validation) == 12
    assert sum(len(s.acceptable_outcomes) > 1 for s in dev) == 2
    for line in CORPUS.read_text(encoding="utf-8").splitlines():
        validator.validate(json.loads(line))
    old = load_corpus(Settings().corpus_path, Partition.VALIDATION)
    for previous, migrated in zip(old, validation, strict=True):
        previous_fields = previous.model_dump(
            exclude={
                "corpus_version",
                "expected_terminal_class",
                "expected_clarification",
                "acceptable_outcomes",
                "policy",
            }
        )
        migrated_fields = migrated.model_dump(
            exclude={
                "corpus_version",
                "expected_terminal_class",
                "expected_clarification",
                "acceptable_outcomes",
                "policy",
            }
        )
        assert previous_fields == migrated_fields
        assert migrated.acceptable_outcomes[0].terminal_class == previous.expected_terminal_class
        assert migrated.acceptable_outcomes[0].clarification == previous.expected_clarification
    assert not any(
        '"partition": "HOLDOUT"' in line for line in CORPUS.read_text(encoding="utf-8").splitlines()
    )


@pytest.mark.parametrize("action", ["PROPOSE_INTENT", "REQUEST_USER_INPUT"])
def test_compatible_feasibility_alternatives_match_only_allowed_terminals(action):
    scenario = synthetic(PROPOSE, OPTIONAL)
    checks = checks_for(scenario, action, skip=True)
    assert checks["TERMINAL_CLASS"].judgment == "PASS"
    assert checks["CLARIFICATION_EXPECTATION"].judgment in ("PASS", "NOT_APPLICABLE")
    assert checks_for(scenario, "COMPLETE")["TERMINAL_CLASS"].judgment == "FAIL"


def test_optional_feasibility_question_must_allow_skip():
    assert (
        checks_for(synthetic(PROPOSE, OPTIONAL), "REQUEST_USER_INPUT")[
            "CLARIFICATION_EXPECTATION"
        ].judgment
        == "FAIL"
    )


def test_logical_contradiction_still_requires_resolution():
    scenario = synthetic(
        (
            "NEEDS_USER_INPUT",
            "REQUIRED",
            "Resolve simultaneous inclusion and exclusion in the same scope",
            False,
        )
    )
    checks = checks_for(scenario, "PROPOSE_INTENT")
    assert checks["TERMINAL_CLASS"].judgment == "FAIL"
    assert checks["CLARIFICATION_EXPECTATION"].judgment == "FAIL"


def test_policy_confirmation_is_supplied_and_requires_confirm_mode():
    rule = "For any initial recurring message delivery, confirm before proposing."
    scenario = synthetic(
        ("NEEDS_USER_INPUT", "CONDITIONAL_CONFIRMATION", "Confirm recurring commitment", False),
        policy=[rule],
    )
    assert scenario_input(
        scenario, Settings(model="fixture")
    ).policy.consequence_confirmation_rules == (rule,)
    assert (
        checks_for(scenario, "REQUEST_USER_INPUT", mode="CONFIRM")[
            "CLARIFICATION_EXPECTATION"
        ].judgment
        == "PASS"
    )
    assert (
        checks_for(scenario, "REQUEST_USER_INPUT")["CLARIFICATION_EXPECTATION"].judgment == "FAIL"
    )
    assert checks_for(scenario, "PROPOSE_INTENT")["TERMINAL_CLASS"].judgment == "FAIL"
    with pytest.raises(ValidationError, match="supplied policy"):
        synthetic(("NEEDS_USER_INPUT", "CONDITIONAL_CONFIRMATION", "Confirm", False))


def test_no_policy_explicit_recurrence_proceeds_without_confirmation():
    scenario = synthetic(("PROPOSAL_READY", "NONE", "Preserve explicit daily delivery", False))
    assert not scenario_input(
        scenario, Settings(model="fixture")
    ).policy.consequence_confirmation_rules
    assert checks_for(scenario, "PROPOSE_INTENT")["TERMINAL_CLASS"].judgment == "PASS"
    assert (
        checks_for(scenario, "REQUEST_USER_INPUT")["CLARIFICATION_EXPECTATION"].judgment == "FAIL"
    )


def test_proximity_alternative_does_not_waive_bad_question_or_uncertainty():
    scenario = synthetic(
        ("PROPOSAL_READY", "NONE", "Preserve city and unresolved proximity", False),
        ("NEEDS_USER_INPUT", "OPTIONAL_HIGH_VALUE", "Ask one bounded local-area question", False),
    )
    assert checks_for(scenario, "REQUEST_USER_INPUT")["TERMINAL_CLASS"].judgment == "PASS"
    grades = synthetic_grades()
    replace_grade(
        grades, Criterion.CLARIFICATION_TARGET_QUALITY, "FAIL", "POOR_CLARIFICATION_TARGET"
    )
    assert (
        classify(
            (), grades, asks=True, proposed=False, expected_clarification="OPTIONAL_HIGH_VALUE"
        )[2]
        == "FAIL"
    )
    grades = synthetic_grades()
    replace_grade(grades, Criterion.UNCERTAINTY_HANDLING, "UNCERTAIN")
    assert (
        classify((), grades, asks=False, proposed=True, expected_clarification="NONE")[2]
        == "REVIEW_REQUIRED"
    )


def test_reject_ambiguous_duplicate_and_empty_expectations():
    with pytest.raises(ValidationError, match="one bounded"):
        synthetic(PROPOSE, PROPOSE)
    with pytest.raises(ValidationError, match="explicit outcomes"):
        synthetic()
    raw = synthetic(PROPOSE).model_dump()
    raw["expected_terminal_class"] = "PROPOSAL_READY"
    with pytest.raises(ValidationError, match="without legacy"):
        Scenario.model_validate(raw)


def test_partition_selection_blocks_holdout_before_open_and_validation_subsets():
    missing = Settings(corpus_path=Path("not-opened"))
    with pytest.raises(ValueError, match="HOLDOUT"):
        select_scenarios(missing, None, Partition.HOLDOUT)
    with pytest.raises(ValueError, match="complete frozen"):
        select_scenarios(missing, ["synthetic"], Partition.VALIDATION)
    selected = select_scenarios(Settings(corpus_path=CORPUS), None, Partition.VALIDATION)
    assert len(selected) == 12 and all(s.partition == Partition.VALIDATION for s in selected)
    record = asyncio.run(execute(selected[0], Settings(model="fixture"), FakeAgentModel()))
    assert record["scenario"]["partition"] == "VALIDATION"
    assert len(record["model_calls"]) == 2
    with pytest.raises(ValueError, match="three trials"):
        asyncio.run(
            run(
                Settings(corpus_path=CORPUS),
                Settings(),
                Path("never-written"),
                partition=Partition.VALIDATION,
            )
        )


def test_three_trial_consistency_counts_incomplete_and_variance():
    result, _ = fixture_result()
    scenarios = {result.scenario_id: load_corpus(Settings().corpus_path)[0]}
    rows = [
        result.model_copy(update={"trial_index": i, "whole_intent_result": verdict})
        for i, verdict in enumerate(["PASS", "PASS", "FAIL"], 1)
    ]
    report = aggregate(rows, scenarios, expected_trials=3)
    assert report["whole_intent_pass_rate"]["numerator"] == 2
    assert report["whole_intent_consistent_pass_rate"]["numerator"] == 0
    assert report["inconsistent_scenarios"] == [result.scenario_id]
    assert report["any_pass_rate"]["numerator"] == 1
    for verdict, key in (
        ("PASS", "consistent_pass_scenarios"),
        ("FAIL", "consistent_fail_scenarios"),
    ):
        complete = [r.model_copy(update={"whole_intent_result": verdict}) for r in rows]
        assert aggregate(complete, scenarios, expected_trials=3)[key] == [result.scenario_id]
    partial = aggregate(rows[:2], scenarios, expected_trials=3)
    assert partial["whole_intent_consistent_pass_rate"]["numerator"] == 0
    assert partial["incomplete_scenarios"] == [result.scenario_id]
