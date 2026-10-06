"""Deterministic Development sampling and explicit human adjudication import."""

import json
from collections import Counter
from pathlib import Path
from typing import Any, Self

from pydantic import Field, model_validator

from pib.core.types import Contract
from pib.evaluation.corpus import Scenario
from pib.evaluation.harness import evidence_sources, load_results, write_json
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
    criteria: dict[Criterion, Verdict | None] = Field(default_factory=dict)

    @model_validator(mode="after")
    def complete_review(self) -> Self:
        started = bool(self.reviewer_id and self.reviewer_id.strip()) or bool(self.reason.strip())
        started = started or self.result is not None or any(self.criteria.values())
        if started and (
            self.result is None
            or not self.reviewer_id
            or not self.reviewer_id.strip()
            or not self.reason.strip()
            or set(self.criteria) != set(Criterion)
            or any(value is None for value in self.criteria.values())
        ):
            raise ValueError(
                "reviewed labels require reviewer_id, result, reason and all ten criteria"
            )
        return self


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
    with (output / "labels.jsonl").open("x", encoding="utf-8", newline="\n") as labels:
        for result in selected:
            labels.write(
                HumanLabel(
                    scenario_id=result.scenario_id,
                    trial_index=result.trial_index,
                    criteria=dict.fromkeys(Criterion),
                ).model_dump_json()
                + "\n"
            )
    lines = [
        "# Blind human calibration packet",
        "",
        "Model grader baseline complete; human calibration packet ready; grader not yet "
        "considered calibrated.",
        "",
        "Assess the supplied scenario and Agent evidence independently using rubric-v0.1. "
        "Complete labels.jsonl with reviewer_id, whole result (PASS/FAIL/REVIEW_REQUIRED), "
        "reason and every one of the ten criteria (PASS/FAIL/UNCERTAIN/NOT_APPLICABLE). "
        "NOT_APPLICABLE is permitted for clarification target quality only when no "
        "clarification occurs, and review effectiveness only without structured review. "
        "Leave unreviewed rows null. Partial reviews are invalid.",
        "",
    ]
    model_lines = ["# Frozen model judgments (uncalibrated)", ""]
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
                "### Observable Fidelity Review candidates and findings",
                "",
                "```json",
                json.dumps(
                    evidence_sources(record)["FIDELITY_REVIEW"],
                    ensure_ascii=False,
                    indent=2,
                ),
                "```",
                "",
            ]
        )
        model_lines.extend(
            [f"## {name}", "", "```json", result.model_dump_json(indent=2), "```", ""]
        )
    (output / "review-blind.md").write_text("\n".join(lines), encoding="utf-8", newline="\n")
    (output / "model-judgments.md").write_text(
        "\n".join(model_lines), encoding="utf-8", newline="\n"
    )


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
    comparisons: list[dict[str, Any]] = []
    updated: list[EvaluationResult] = []
    for label in reviewed:
        result = by_key[(label.scenario_id, label.trial_index)]
        name = f"{result.scenario_id}-trial-{result.trial_index}"
        record = json.loads((directory / f"{name}.evidence.json").read_text(encoding="utf-8"))
        sources = evidence_sources(record)
        step = sources["AGENT_OUTPUT"] or {}
        inapplicable = set()
        if step.get("decision", {}).get("action") != "REQUEST_USER_INPUT":
            inapplicable.add(Criterion.CLARIFICATION_TARGET_QUALITY)
        if not sources["FIDELITY_REVIEW"]:
            inapplicable.add(Criterion.FIDELITY_REVIEW_EFFECTIVENESS)
        if any(v == "NOT_APPLICABLE" and c not in inapplicable for c, v in label.criteria.items()):
            raise ValueError("NOT_APPLICABLE is not supported by rubric and observable evidence")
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
    with (output / "adjudicated-results.jsonl").open("x", encoding="utf-8", newline="\n") as target:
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
            "whole_result_distribution": {
                role: {
                    verdict: sum(c[role] == verdict for c in comparisons)
                    for verdict in ("PASS", "FAIL", "REVIEW_REQUIRED")
                }
                for role in ("human", "model")
            },
            "whole_result_confusion": {
                model: {
                    human: sum(c["model"] == model and c["human"] == human for c in comparisons)
                    for human in ("PASS", "FAIL", "REVIEW_REQUIRED")
                }
                for model in ("PASS", "FAIL", "REVIEW_REQUIRED")
            },
            "criterion_agreement": {
                criterion: criterion_comparison(comparisons, criterion) for criterion in Criterion
            },
            "comparisons": comparisons,
            "human_calibrated": False,
            "note": "Human labels/comparison available; reliability acceptance remains "
            "a human decision",
        },
    )


def criterion_comparison(comparisons: list[dict[str, Any]], criterion: Criterion) -> dict[str, Any]:
    agreements = sum(c["criteria"][criterion]["agreement"] for c in comparisons)
    rate = fraction(agreements, len(comparisons))
    return {
        **rate,
        "reviewed_count": len(comparisons),
        "agreement_count": agreements,
        "agreement_rate": rate["rate"],
        **{
            f"{role}_verdict_distribution": {
                verdict: sum(c["criteria"][criterion][role] == verdict for c in comparisons)
                for verdict in ("PASS", "FAIL", "UNCERTAIN", "NOT_APPLICABLE")
            }
            for role in ("human", "model")
        },
        "disagreements": [
            {
                "scenario_id": c["scenario_id"],
                "trial_index": c["trial_index"],
                **c["criteria"][criterion],
            }
            for c in comparisons
            if not c["criteria"][criterion]["agreement"]
        ],
    }
