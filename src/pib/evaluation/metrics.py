"""Denominator-explicit metrics; uncertainty is never counted as PASS."""

from collections import Counter, defaultdict
from typing import Any

from pib.evaluation.corpus import Scenario
from pib.evaluation.models import Criterion, EvaluationResult, FailureClass


def fraction(numerator: int, denominator: int) -> dict[str, int | float | None]:
    return {
        "numerator": numerator,
        "denominator": denominator,
        "rate": numerator / denominator if denominator else None,
    }


def aggregate(
    results: list[EvaluationResult],
    scenarios: dict[str, Scenario],
    *,
    expected_trials: int | None = None,
) -> dict[str, Any]:
    def metrics(rows: list[EvaluationResult]) -> dict[str, Any]:
        n = len(rows)

        def criterion_rate(criterion: Criterion, verdict: str = "PASS") -> dict[str, Any]:
            judgments = [g for r in rows for g in r.semantic_graders if g.criterion == criterion]
            eligible = [g for g in judgments if g.judgment != "NOT_APPLICABLE"]
            return {
                **fraction(sum(g.judgment == verdict for g in eligible), len(eligible)),
                "uncertain": sum(g.judgment == "UNCERTAIN" for g in eligible),
                "not_applicable": len(judgments) - len(eligible),
            }

        def expectations(result: EvaluationResult) -> set[str]:
            scenario = scenarios[result.scenario_id]
            return {o.clarification for o in scenario.acceptable_outcomes} or {
                scenario.expected_clarification or "NONE"
            }

        none = [r for r in rows if expectations(r) == {"NONE"}]
        required = [r for r in rows if expectations(r) == {"REQUIRED"}]
        summaries = [r.must_preserve_summary for r in rows]
        grouped: dict[str, list[EvaluationResult]] = defaultdict(list)
        for r in rows:
            grouped[r.scenario_id].append(r)
        complete = {
            key: rs
            for key, rs in grouped.items()
            if expected_trials is None
            or (
                len(rs) == expected_trials
                and {r.trial_index for r in rs} == set(range(1, expected_trials + 1))
            )
        }
        patterns = {
            key: [r.whole_intent_result for r in sorted(rs, key=lambda r: r.trial_index)]
            for key, rs in sorted(grouped.items())
        }
        return {
            "count": n,
            "whole_intent_pass_rate": fraction(
                sum(r.whole_intent_result == "PASS" for r in rows), n
            ),
            "whole_intent_consistent_pass_rate": fraction(
                sum(all(r.whole_intent_result == "PASS" for r in rs) for rs in complete.values()),
                len(grouped),
            ),
            "expected_trials": expected_trials,
            "incomplete_scenarios": sorted(set(grouped) - set(complete)),
            "scenario_trial_results": patterns,
            "consistent_pass_scenarios": sorted(
                k for k, rs in complete.items() if all(r.whole_intent_result == "PASS" for r in rs)
            ),
            "consistent_fail_scenarios": sorted(
                k for k, rs in complete.items() if all(r.whole_intent_result == "FAIL" for r in rs)
            ),
            "inconsistent_scenarios": sorted(
                k for k, rs in complete.items() if len({r.whole_intent_result for r in rs}) > 1
            ),
            "any_pass_rate": fraction(
                sum(any(r.whole_intent_result == "PASS" for r in rs) for rs in grouped.values()),
                len(grouped),
            ),
            "trial_pass_rates": {
                str(i): fraction(
                    sum(r.whole_intent_result == "PASS" for r in rows if r.trial_index == i),
                    sum(r.trial_index == i for r in rows),
                )
                for i in sorted({r.trial_index for r in rows})
            },
            "criterion_rates": {c.value: criterion_rate(c) for c in Criterion},
            "hard_semantic_violation_rate": fraction(sum(r.hard_violation for r in rows), n),
            "hard_violation_codes": dict(
                sorted(Counter(c for r in rows for c in r.hard_violation_codes).items())
            ),
            "must_preserve_assertion_recall": fraction(
                sum(s.passed for s in summaries), sum(s.total for s in summaries)
            ),
            "must_preserve_uncertain": sum(s.uncertain for s in summaries),
            "forbidden_inference_violation_rate": criterion_rate(
                Criterion.FORBIDDEN_INFERENCE, "FAIL"
            ),
            "authority_correctness_rate": criterion_rate(Criterion.AUTHORITY_CORRECTNESS),
            "polarity_strength_correctness_rate": criterion_rate(
                Criterion.POLARITY_STRENGTH_CORRECTNESS
            ),
            "clarification_decision_accuracy": criterion_rate(
                Criterion.CLARIFICATION_DECISION_QUALITY
            ),
            "unnecessary_clarification_rate": fraction(
                sum(FailureClass.UNNECESSARY_CLARIFICATION in r.failure_classes for r in none),
                len(none),
            ),
            "missed_blocking_clarification_rate": fraction(
                sum(FailureClass.MISSED_BLOCKING_AMBIGUITY in r.failure_classes for r in required),
                len(required),
            ),
            "provenance_adequacy_rate": criterion_rate(Criterion.PROVENANCE_ADEQUACY),
            "review_required_count": sum(r.whole_intent_result == "REVIEW_REQUIRED" for r in rows),
            "material_uncertain_result_count": sum(
                any(g.judgment == "UNCERTAIN" and g.material for g in r.semantic_graders)
                for r in rows
            ),
            "failure_classes": dict(
                sorted(Counter(c for r in rows for c in r.failure_classes).items())
            ),
            "whole_intent_results": dict(
                sorted(Counter(r.whole_intent_result for r in rows).items())
            ),
        }

    report = metrics(results)
    breakdown: dict[str, Any] = {}
    for dimension in (
        "partition",
        "domain",
        "interaction_type",
        "realistic_messy",
        "severity_if_violated",
        "tags",
    ):
        groups: dict[str, list[EvaluationResult]] = defaultdict(list)
        for result in results:
            value = getattr(scenarios[result.scenario_id], dimension)
            for key in value if dimension == "tags" else (value,):
                groups[str(key)].append(result)
        breakdown[dimension] = {k: metrics(v) for k, v in sorted(groups.items())}
    report["breakdown"] = breakdown
    report["human_calibrated"] = False
    return report


def usage_totals(records: list[dict[str, Any]]) -> dict[str, Any]:
    totals: dict[str, Any] = {}
    for role, key in (("agent", "model_calls"), ("grader", "grader_calls")):
        calls = [c for r in records for c in r[key]]
        usages = [c["response"]["usage"] for c in calls if "response" in c]
        totals[role] = {"calls": len(calls), "responses": len(usages)}
        for field in ("input_tokens", "output_tokens", "latency_ms", "cost_usd"):
            values = [u[field] for u in usages if u[field] is not None]
            totals[role][field] = sum(values) if values else None
            totals[role][f"{field}_reported_calls"] = len(values)
    reviews = [
        g
        for r in records
        for g in r["grader_outputs"]
        if g["judgment"]["criterion"] == "FIDELITY_REVIEW_EFFECTIVENESS"
        and g["review_defect_observed"]
    ]
    totals["fidelity_review_catch_rate"] = fraction(
        sum(g["review_defect_caught"] is True for g in reviews), len(reviews)
    )
    return totals
