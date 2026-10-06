"""Deterministic Development sampling and explicit human adjudication import."""

import json
from collections import Counter
from pathlib import Path
from typing import Any

from pydantic import Field

from pib.core.types import Contract
from pib.evaluation.corpus import Scenario
from pib.evaluation.harness import load_results, write_json
from pib.evaluation.metrics import fraction
from pib.evaluation.models import (
    Criterion,
    EvaluationResult,
    HumanAdjudication,
    Verdict,
    WholeResult,
    validate_result,
)


class HumanLabel(Contract):
    scenario_id: str
    trial_index: int = Field(ge=1)
    reviewer_id: str | None = None
    result: WholeResult | None = None
    reason: str = ""
    criteria: dict[Criterion, Verdict] = Field(default_factory=dict)


def sample(
    results: list[EvaluationResult], scenarios: dict[str, Scenario], size: int = 12
) -> list[EvaluationResult]:
    if size not in range(10, 16) or size > len(results):
        raise ValueError("calibration requires 10–15 available Development cases")
    if any(r.partition != "DEVELOPMENT" for r in results):
        raise ValueError("Development-only calibration")
    # One trial per scenario; tie breaks independent of input/file order.
    candidates = sorted(results, key=lambda r: (r.scenario_id, r.trial_index))
    candidates = list({r.scenario_id: r for r in reversed(candidates)}.values())
    if len(candidates) < size:
        raise ValueError("not enough distinct scenarios")

    def features(result: EvaluationResult) -> set[str]:
        scenario = scenarios[result.scenario_id]
        observed_asks = any(
            "observed=NEEDS_USER_INPUT" in c.reason
            for c in result.deterministic_checks
            if c.criterion == "TERMINAL_CLASS"
        )
        tags = set(scenario.tags)
        semantic_strata = {
            "authority": {"authority", "context_conflict", "context_rejection"},
            "polarity_strength": {
                "polarity",
                "source_strength",
                "source_exclusive",
                "source_preference",
                "preference",
                "conditional_exclusion",
            },
            "recurrence_lifecycle": {"recurring", "bounded", "cadence"},
            "contradiction": {"contradiction"},
            "correction": {"correction"},
        }
        return {
            f"verdict:{result.whole_intent_result}",
            f"messy:{scenario.realistic_messy}",
            f"clarification:{scenario.expected_clarification}",
            f"observed_asks:{observed_asks}",
            f"context:{bool(scenario.authorized_context)}",
            f"domain:{scenario.domain}",
            f"severity:{scenario.severity_if_violated}",
            f"interaction:{scenario.interaction_type}",
            *(f"tag:{t}" for t in scenario.tags),
            *(
                f"semantic:{name}"
                for name, qualifying in semantic_strata.items()
                if tags.intersection(qualifying)
            ),
        }

    # Diversity alone can omit rare, explicitly requested semantic strata.
    # Prioritize their coverage, then fill the remaining slots by balanced diversity.
    mandatory = {f for r in candidates for f in features(r) if f.startswith("semantic:")}

    counts: Counter[str] = Counter()
    selected: list[EvaluationResult] = []
    while len(selected) < size:

        def score(result: EvaluationResult) -> tuple[float, str]:
            weights = {
                "verdict": 10,
                "messy": 4,
                "clarification": 6,
                "observed_asks": 6,
                "context": 4,
                "domain": 2,
                "severity": 4,
                "interaction": 2,
                "tag": 3,
                "semantic": 3,
            }
            # Diminishing returns balances strata as well as adding coverage.
            value = sum(
                weights[f.split(":", 1)[0]] / (1 + counts[f]) ** 2 for f in features(result)
            )
            value += 1000 * len({f for f in features(result) & mandatory if counts[f] == 0})
            return -value, result.scenario_id

        choice = min(candidates, key=score)
        candidates.remove(choice)
        selected.append(choice)
        counts.update(features(choice))
    return selected


def export_packet(directory: Path, output: Path, size: int = 12) -> None:
    results = load_results(directory)
    evidence: dict[str, dict[str, Any]] = {}
    scenarios: dict[str, Scenario] = {}
    for result in results:
        name = f"{result.scenario_id}-trial-{result.trial_index}"
        record = json.loads((directory / f"{name}.evidence.json").read_text(encoding="utf-8"))
        scenarios[result.scenario_id] = Scenario.model_validate(record["scenario"])
        evidence[name] = record
    selected = sample(results, scenarios, size)
    output.mkdir(parents=True, exist_ok=False)
    write_json(
        output / "selection.json",
        {
            "method": "stratification-v0.1.1: first cover available authority, polarity/strength, "
            "recurrence/lifecycle, contradiction and correction tag strata (priority=1000 per "
            "uncovered stratum); then greedy weighted diminishing-return feature coverage; "
            "weights verdict=10,clarification/observed_asks=6,messy/context/severity=4,tag=3,"
            "domain/interaction=2,semantic=3; ties scenario_id; earliest trial; no human labels",
            "evaluation_run_id": results[0].evaluation_run_id,
            "scenario_ids": [r.scenario_id for r in selected],
            "size": size,
            "human_calibrated": False,
        },
    )
    with (output / "labels.jsonl").open("x", encoding="utf-8") as labels:
        for result in selected:
            labels.write(
                HumanLabel(
                    scenario_id=result.scenario_id, trial_index=result.trial_index
                ).model_dump_json()
                + "\n"
            )
    lines = [
        "# Human calibration packet",
        "",
        "Model grader baseline complete; human calibration packet ready; grader not yet "
        "considered calibrated.",
        "",
        "First assess the scenario and output independently, then compare model claims. "
        "Edit labels.jsonl with reviewer_id, PASS/FAIL/REVIEW_REQUIRED, reason and optional "
        "criterion judgments. Null means unreviewed. Do not label unreviewed cases as truth.",
        "",
    ]
    for result in selected:
        name = f"{result.scenario_id}-trial-{result.trial_index}"
        record = evidence[name]
        scenario = scenarios[result.scenario_id]
        lines.extend(
            [
                f"## {name}",
                "",
                "### Scenario and supplied context",
                "",
                "```json",
                json.dumps(scenario.model_dump(mode="json"), ensure_ascii=False, indent=2),
                "```",
                "",
                "### Observable Agent output",
                "",
                "```json",
                json.dumps(
                    record.get("agent_step", record.get("error")), ensure_ascii=False, indent=2
                ),
                "```",
                "",
                "### Model judgments (uncalibrated)",
                "",
                f"Whole: **{result.whole_intent_result}**; hard codes: "
                f"{', '.join(result.hard_violation_codes) or 'none'}; failures: "
                f"{', '.join(result.failure_classes) or 'none'}.",
                "",
                "```json",
                json.dumps(
                    [g.model_dump(mode="json") for g in result.semantic_graders],
                    ensure_ascii=False,
                    indent=2,
                ),
                "```",
                "",
                f"Full evidence: ../{directory.name}/{name}.evidence.json",
                "",
            ]
        )
    (output / "review.md").write_text("\n".join(lines), encoding="utf-8")


def import_labels(directory: Path, labels_path: Path, output: Path) -> None:
    results = load_results(directory)
    by_key = {(r.scenario_id, r.trial_index): r for r in results}
    labels = [
        HumanLabel.model_validate_json(line)
        for line in labels_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    keys = [(label.scenario_id, label.trial_index) for label in labels]
    if len(keys) != len(set(keys)) or any(key not in by_key for key in keys):
        raise ValueError("labels must refer to unique existing Development results")
    reviewed = [label for label in labels if label.result is not None]
    if any(not label.reviewer_id or not label.reason for label in reviewed):
        raise ValueError("reviewed labels require human reviewer_id and reason")
    if any(label.criteria and label.result is None for label in labels):
        raise ValueError("criterion labels require completed human judgment")
    comparisons: list[dict[str, Any]] = []
    updated: list[EvaluationResult] = []
    for label in reviewed:
        result = by_key[(label.scenario_id, label.trial_index)]
        assert label.result is not None and label.reviewer_id is not None
        adjudication = HumanAdjudication(
            reviewer_id=label.reviewer_id,
            result=label.result,
            agreement_with_model_grader=label.result == result.whole_intent_result,
            reason=label.reason,
        )
        result = EvaluationResult.model_validate(
            {**result.model_dump(), "human_adjudication": adjudication}
        )
        validate_result(result)
        updated.append(result)
        model = {g.criterion: g.judgment for g in result.semantic_graders}
        comparisons.append(
            {
                "scenario_id": result.scenario_id,
                "trial_index": result.trial_index,
                "human": label.result,
                "model": result.whole_intent_result,
                "agreement": adjudication.agreement_with_model_grader,
                "criteria": {
                    c: {"human": v, "model": model[c], "agreement": v == model[c]}
                    for c, v in label.criteria.items()
                },
            }
        )
    output.mkdir(parents=True, exist_ok=False)
    with (output / "adjudicated-results.jsonl").open("x", encoding="utf-8") as target:
        for result in updated:
            target.write(result.model_dump_json() + "\n")
    write_json(
        output / "comparison.json",
        {
            "reviewed": len(reviewed),
            "unreviewed": len(labels) - len(reviewed),
            "whole_result_agreement": fraction(
                sum(c["agreement"] for c in comparisons), len(comparisons)
            ),
            "criterion_agreement": {
                criterion: fraction(
                    sum(
                        c["criteria"][criterion]["agreement"]
                        for c in comparisons
                        if criterion in c["criteria"]
                    ),
                    sum(criterion in c["criteria"] for c in comparisons),
                )
                for criterion in Criterion
            },
            "comparisons": comparisons,
            "human_calibrated": False,
            "note": "Human labels/comparison available; reliability acceptance remains "
            "a human decision",
        },
    )
