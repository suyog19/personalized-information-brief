"""Per-run outcome, failure stage and trace coverage for the Admin Overall analysis.

Pure projection over records the runtime already retains: the runtime run snapshot
(status, error, usage), its MODEL operation receipts, a few research lifecycle events
and the count of captured trace attempts. Only codes, categories and counts leave this
module; review text, prompts and responses never do.
"""

import re
from collections import Counter
from typing import Any

# Operation-ref suffix -> stage label, most specific first.
# Suffixes such as ":reference-repair:1" or ":0" (repairs and retries) belong to the same stage.
_OPERATION_STAGES = (
    (re.compile(r":brief:fidelity(?::|$)"), "brief fidelity"),
    (re.compile(r":brief:compose(?::|$)"), "brief composition"),
    (re.compile(r":review(?::|$)"), "independent review"),
    (re.compile(r":propose(?::|$)"), "proposal"),
    (re.compile(r":decide(?::|$)"), "research step"),
    (re.compile(r"^tool:"), "tool call"),
)
_STAGE_ORDER = {
    "research step": 0,
    "proposal": 1,
    "independent review": 2,
    "brief composition": 3,
    "brief fidelity": 4,
}
_EVENT_STAGES = {
    "evaluation.started": "independent review",
    "evaluation.completed": "publication decision",
    "publication.decision": "publication decision",
    "publication.withheld": "publication decision",
    "brief.composition.started": "brief composition",
    "brief.composition.completed": "brief publication",
    "research.correction.admission": "correction",
    "research.correction.started": "correction",
    "research.correction.completed": "correction",
}
_SEVERITY = {"CRITICAL": 3, "MATERIAL": 2, "MINOR": 1}
_STEP = re.compile(r":research-action:(\d+):")


def operation_stage(operation_ref: str | None) -> str | None:
    if not operation_ref:
        return None
    for pattern, stage in _OPERATION_STAGES:
        if pattern.search(operation_ref):
            return stage
    return None


def _step(operation_ref: str) -> int | None:
    match = _STEP.search(operation_ref)
    return int(match[1]) if match else None


def _int(value: Any) -> int | None:
    return value if type(value) is int and value >= 0 else None


def _failure_stage(row: dict[str, Any]) -> str:
    error = row.get("error") or {}
    last = row.get("last_event") or {}
    stage = operation_stage(error.get("operation_ref")) or operation_stage(
        last.get("operation_ref")
    )
    if stage:
        return stage
    kind = last.get("kind")
    if kind in _EVENT_STAGES:
        return _EVENT_STAGES[kind]
    if kind and kind.startswith("research."):
        return "research step"
    return "before research" if not kind else "research step"


def _top_issue(review: dict[str, Any] | None) -> dict[str, str] | None:
    issues = [i for i in (review or {}).get("issues") or [] if isinstance(i, dict)]
    if not issues:
        return None
    top = max(issues, key=lambda i: _SEVERITY.get(str(i.get("severity")), 0))
    return {
        "category": str(top.get("category") or "unknown"),
        "severity": str(top.get("severity") or "unknown"),
    }


def _number(value: Any) -> float | None:
    return float(value) if type(value) in (int, float) and value >= 0 else None


def _counts(value: Any, keys: tuple[str, ...]) -> dict[str, int] | None:
    if not isinstance(value, dict):
        return None
    return {key: _int(value.get(key)) or 0 for key in keys}


def _review(review: dict[str, Any] | None) -> dict[str, Any] | None:
    """Verdict and issue counts by severity; never the review text."""
    if not review or not review.get("verdict"):
        return None
    severities = Counter(
        str(i.get("severity") or "UNKNOWN")
        for i in review.get("issues") or []
        if isinstance(i, dict)
    )
    return {"verdict": str(review["verdict"]), "issues": dict(sorted(severities.items()))}


def project_run(row: dict[str, Any]) -> dict[str, Any]:
    status = row.get("status")
    error = row.get("error") or {}
    publication = row.get("publication") or {}
    decision = row.get("decision")
    composition = row.get("composition") or {}
    review = row.get("review")
    top_issue = _top_issue(review)
    reason: dict[str, Any] | None
    if status == "FAILED":
        outcome, stage = "FAILED", _failure_stage(row)
        reason = {"code": error.get("code") or "UNKNOWN", "category": error.get("category")}
        if isinstance(row.get("rejection"), str):
            reason["detail"] = row["rejection"][:300]
    elif status == "CANCELLED":
        outcome, stage, reason = "CANCELLED", _failure_stage(row), None
    elif status == "COMPLETED":
        if publication.get("disposition") == "PUBLISHED":
            outcome, stage = "PUBLISHED", "published"
            reason = {"code": publication.get("reason"), "category": decision}
        elif decision == "WITHHELD":
            outcome, stage = "WITHHELD", "publication decision"
            reason = {
                "code": "WITHHELD_BY_REVIEW",
                "category": (review or {}).get("verdict"),
                "top_issue": top_issue,
            }
        elif composition.get("disposition") not in (None, "ELIGIBLE") or publication.get(
            "disposition"
        ):
            outcome, stage = "WITHHELD", "brief fidelity"
            reason = {
                "code": composition.get("withholding_reason")
                or publication.get("reason")
                or "BRIEF_WITHHELD",
                "category": composition.get("disposition") or publication.get("disposition"),
            }
        else:
            outcome, stage, reason = "COMPLETED_NO_BRIEF", "completed", None
    else:
        outcome, stage, reason = "IN_PROGRESS", _failure_stage(row), None

    operations = [o for o in row.get("operations") or [] if isinstance(o, dict)]
    model_ops = sorted(
        (o for o in operations if o.get("operation_ref")),
        key=lambda o: (
            _step(o["operation_ref"]) if _step(o["operation_ref"]) is not None else 10**6,
            _STAGE_ORDER.get(operation_stage(o["operation_ref"]) or "", 9),
            o["operation_ref"],
        ),
    )
    usage = row.get("usage") or {}
    expected = sum(_int(o.get("attempt_count")) or 1 for o in model_ops)
    if not model_ops:
        expected = _int(usage.get("model_calls")) or 0
    captured = _int(row.get("captured_attempts")) or 0
    captured_refs = set(row.get("captured_operation_refs") or [])
    missing = [o["operation_ref"] for o in model_ops if o["operation_ref"] not in captured_refs]
    coverage = (
        "NO_MODEL_CALLS"
        if expected == 0
        else "NOT_CAPTURED"
        if captured == 0
        else "COMPLETE"
        if captured >= expected and not missing
        else "PARTIAL"
    )
    return {
        "research_run_ref": row.get("research_run_ref"),
        "runtime_run_ref": row.get("runtime_run_ref"),
        "tracking_ref": row.get("tracking_ref"),
        "title": row.get("title"),
        "created_at": row.get("created_at"),
        "updated_at": row.get("updated_at"),
        "runtime_status": status,
        "outcome": outcome,
        "stage": stage,
        "reason": reason,
        "usage": {
            key: usage.get(key)
            for key in (
                "model_calls",
                "tool_calls",
                "steps",
                "input_tokens",
                "output_tokens",
                "cost_usd",
                "latency_ms",
            )
        },
        "trace_coverage": {
            "status": coverage,
            "expected_model_attempts": expected,
            "captured_model_attempts": captured,
            "usage_input_tokens": _int(usage.get("input_tokens")),
            "captured_input_tokens": _int(row.get("captured_input_tokens")),
            "missing_stages": sorted(
                {operation_stage(ref) or "other" for ref in missing},
                key=lambda s: _STAGE_ORDER.get(s, 9),
            ),
        },
        "model_operations": [
            {
                "step": _step(o["operation_ref"]),
                "stage": operation_stage(o["operation_ref"]) or "other",
                "status": o.get("status"),
                "error_code": o.get("error_code"),
                "input_tokens": _int(o.get("input_tokens")),
                "output_tokens": _int(o.get("output_tokens")),
                "latency_ms": _int(o.get("latency_ms")),
                "cost_usd": _number(o.get("cost_usd")),
            }
            for o in model_ops
        ],
        "review": _review(review),
        "evidence": _counts(row.get("evidence"), ("findings", "requirements", "established")),
        "tools": _counts(
            row.get("tools"), ("searches", "search_failures", "inspections", "inspections_blocked")
        ),
        "source_mode": row.get("source_mode"),
        # Receipt sums: the run's usage cost includes paid tools, so split it.
        "costs": {
            "model_usd": _number((row.get("costs") or {}).get("model_usd")),
            "tool_usd": _number((row.get("costs") or {}).get("tool_usd")),
        },
        "captured_prompt_versions": [
            str(v) for v in row.get("captured_prompt_versions") or [] if isinstance(v, str)
        ],
    }


def summarize(items: list[dict[str, Any]]) -> dict[str, Any]:
    outcomes = Counter(item["outcome"] for item in items)
    failures: Counter[tuple[str, str | None, str, str | None]] = Counter()
    withheld: Counter[tuple[str, str | None, str]] = Counter()
    for item in items:
        reason = item.get("reason") or {}
        if item["outcome"] == "FAILED":
            key = (reason.get("code") or "UNKNOWN", reason.get("category"), item["stage"])
            failures[(*key, reason.get("detail"))] += 1
        elif item["outcome"] == "WITHHELD":
            top = reason.get("top_issue") or {}
            withheld[(reason.get("code") or "UNKNOWN", top.get("category"), item["stage"])] += 1
    coverage = Counter(item["trace_coverage"]["status"] for item in items)
    verdicts = Counter(
        (item.get("review") or {}).get("verdict") or "NOT_REVIEWED" for item in items
    )

    def groups(counter: Counter[Any]) -> list[dict[str, Any]]:
        rows = []
        for key, runs in sorted(counter.items(), key=lambda kv: (-kv[1], kv[0][0], kv[0][2])):
            row = {"code": key[0], "category": key[1], "stage": key[2], "runs": runs}
            if len(key) > 3 and key[3]:
                row["detail"] = key[3]
            rows.append(row)
        return rows

    return {
        "runs": len(items),
        "outcomes": dict(sorted(outcomes.items())),
        "failure_groups": groups(failures),
        "withheld_groups": groups(withheld),
        "trace_coverage": dict(sorted(coverage.items())),
        "review_verdicts": dict(sorted(verdicts.items())),
    }
