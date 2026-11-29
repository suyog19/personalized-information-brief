"""Run outcome, failure stage and trace coverage projection (synthetic records)."""

from pib.application.run_outcomes import operation_stage, project_run, summarize

RUN = "res_1"


def op(ref: str, tokens: int, status: str = "SUCCEEDED", attempts: int = 1) -> dict:
    return {
        "operation_ref": f"{RUN}:{ref}",
        "status": status,
        "attempt_count": attempts,
        "input_tokens": tokens,
        "output_tokens": 10,
        "latency_ms": 900,
    }


def row(**overrides: object) -> dict:
    base = {
        "research_run_ref": RUN,
        "runtime_run_ref": "research-runtime:1",
        "status": "COMPLETED",
        "usage": {"model_calls": 3, "input_tokens": 600, "cost_usd": 0.01},
        "operations": [
            op("research-action:1:decide", 220),
            op("research-action:0:decide", 200),
            op("research-action:1:propose", 180),
        ],
        "captured_attempts": 3,
        "captured_input_tokens": 600,
        "captured_operation_refs": [
            f"{RUN}:research-action:0:decide",
            f"{RUN}:research-action:1:decide",
            f"{RUN}:research-action:1:propose",
        ],
    }
    return {**base, **overrides}


def test_operation_stage_labels():
    assert operation_stage("r:research-action:3:decide") == "research step"
    assert operation_stage("r:research-action:3:propose") == "proposal"
    assert operation_stage("r:research-action:3:review") == "independent review"
    assert operation_stage("r:research-action:3:brief:compose:0") == "brief composition"
    assert operation_stage("r:research-action:3:brief:fidelity:0") == "brief fidelity"
    assert operation_stage("tool:abc") == "tool call"
    assert operation_stage("r:research-action:2:propose:reference-repair:1") == "proposal"
    assert operation_stage("r:research-action:2:review:correction:0") == "independent review"
    assert operation_stage("r:research-action:2:brief:fidelity:0") == "brief fidelity"
    assert operation_stage(None) is None


def test_published_run_with_complete_trace_and_ordered_steps():
    result = project_run(
        row(
            publication={"disposition": "PUBLISHED", "reason": "ALL_PUBLICATION_GATES_PASSED"},
            decision="SUPPORTED",
        )
    )
    assert result["outcome"] == "PUBLISHED"
    assert result["reason"] == {"code": "ALL_PUBLICATION_GATES_PASSED", "category": "SUPPORTED"}
    assert result["trace_coverage"]["status"] == "COMPLETE"
    assert result["model_operations"][0]["latency_ms"] == 900
    assert result["captured_prompt_versions"] == []
    assert [(o["step"], o["stage"], o["input_tokens"]) for o in result["model_operations"]] == [
        (0, "research step", 200),
        (1, "research step", 220),
        (1, "proposal", 180),
    ]


def test_failure_stage_prefers_error_operation_then_last_operation_then_event():
    error = {"code": "local_schema_validation", "category": "INVALID_STRUCTURED_OUTPUT"}
    at_op = project_run(
        row(status="FAILED", error={**error, "operation_ref": f"{RUN}:research-action:2:propose"})
    )
    assert (at_op["outcome"], at_op["stage"]) == ("FAILED", "proposal")
    assert at_op["reason"] == {
        "code": "local_schema_validation",
        "category": "INVALID_STRUCTURED_OUTPUT",
    }
    after_op = project_run(
        row(
            status="FAILED",
            error={"code": "RESEARCH_OUTPUT_INVALID", "operation_ref": None},
            last_event={
                "kind": "operation.completed",
                "operation_ref": f"{RUN}:research-action:4:propose",
            },
        )
    )
    assert after_op["stage"] == "proposal"
    by_event = project_run(
        row(status="FAILED", error={}, last_event={"kind": "evaluation.started"})
    )
    assert (by_event["stage"], by_event["reason"]["code"]) == ("independent review", "UNKNOWN")
    assert (
        project_run(row(status="FAILED", error={}, last_event=None))["stage"] == "before research"
    )


def test_withheld_by_review_reports_codes_only():
    result = project_run(
        row(
            decision="WITHHELD",
            review={
                "verdict": "REJECT",
                "issues": [
                    {"category": "style", "severity": "MINOR"},
                    {"category": "coverage", "severity": "CRITICAL"},
                ],
            },
        )
    )
    assert result["outcome"] == "WITHHELD"
    assert result["stage"] == "publication decision"
    assert result["reason"] == {
        "code": "WITHHELD_BY_REVIEW",
        "category": "REJECT",
        "top_issue": {"category": "coverage", "severity": "CRITICAL"},
    }


def test_brief_withheld_and_completed_without_brief():
    brief = project_run(
        row(composition={"disposition": "WITHHELD", "withholding_reason": "FIDELITY"})
    )
    assert (brief["outcome"], brief["stage"], brief["reason"]["code"]) == (
        "WITHHELD",
        "brief fidelity",
        "FIDELITY",
    )
    assert project_run(row())["outcome"] == "COMPLETED_NO_BRIEF"
    assert project_run(row(status="RUNNING"))["outcome"] == "IN_PROGRESS"


def test_partial_coverage_names_missing_stages_and_undercount():
    result = project_run(
        row(
            operations=[
                op("research-action:0:decide", 200),
                op("research-action:0:review", 150, attempts=2),
                op("research-action:0:brief:fidelity:0", 90),
            ],
            captured_attempts=1,
            captured_input_tokens=200,
            captured_operation_refs=[f"{RUN}:research-action:0:decide"],
        )
    )
    coverage = result["trace_coverage"]
    assert coverage["status"] == "PARTIAL"
    assert coverage["expected_model_attempts"] == 4
    assert coverage["captured_model_attempts"] == 1
    assert coverage["missing_stages"] == ["independent review", "brief fidelity"]
    none = project_run(row(captured_attempts=0, captured_operation_refs=[]))
    assert none["trace_coverage"]["status"] == "NOT_CAPTURED"
    empty = project_run(row(operations=[], usage={"model_calls": 0}, captured_attempts=0))
    assert empty["trace_coverage"]["status"] == "NO_MODEL_CALLS"


def test_summary_groups_failures_by_code_category_and_stage():
    failed = {"code": "local_schema_validation", "category": "INVALID_STRUCTURED_OUTPUT"}
    items = [
        project_run(
            row(
                status="FAILED",
                error={**failed, "operation_ref": f"{RUN}:research-action:0:decide"},
            )
        ),
        project_run(
            row(
                status="FAILED",
                error={**failed, "operation_ref": f"{RUN}:research-action:1:decide"},
            )
        ),
        project_run(
            row(
                status="FAILED",
                error={
                    "code": "provider_http_503",
                    "operation_ref": f"{RUN}:research-action:0:decide",
                },
            )
        ),
        project_run(row(decision="WITHHELD", review={"verdict": "REJECT", "issues": []})),
        project_run(
            row(publication={"disposition": "PUBLISHED", "reason": "ALL_PUBLICATION_GATES_PASSED"})
        ),
    ]
    summary = summarize(items)
    assert summary["outcomes"] == {"FAILED": 3, "PUBLISHED": 1, "WITHHELD": 1}
    assert summary["failure_groups"] == [
        {
            "code": "local_schema_validation",
            "category": "INVALID_STRUCTURED_OUTPUT",
            "stage": "research step",
            "runs": 2,
        },
        {"code": "provider_http_503", "category": None, "stage": "research step", "runs": 1},
    ]
    assert summary["withheld_groups"] == [
        {"code": "WITHHELD_BY_REVIEW", "category": None, "stage": "publication decision", "runs": 1}
    ]
    assert summary["trace_coverage"] == {"COMPLETE": 5}


def test_review_evidence_tools_and_verdict_summary():
    reviewed = project_run(
        row(
            decision="WITHHELD",
            review={
                "verdict": "REJECT",
                "issues": [
                    {"category": "coverage", "severity": "CRITICAL"},
                    {"category": "style", "severity": "MINOR"},
                    {"category": "coverage", "severity": "CRITICAL"},
                ],
            },
            evidence={"findings": 1, "requirements": 4, "established": 1},
            tools={"searches": 3, "search_failures": 1, "inspections": 2, "inspections_blocked": 1},
            source_mode="SNAPSHOT",
            costs={"model_usd": 0.004, "tool_usd": 0.01},
        )
    )
    assert reviewed["costs"] == {"model_usd": 0.004, "tool_usd": 0.01}
    assert reviewed["review"] == {"verdict": "REJECT", "issues": {"CRITICAL": 2, "MINOR": 1}}
    assert reviewed["evidence"] == {"findings": 1, "requirements": 4, "established": 1}
    assert reviewed["tools"]["inspections_blocked"] == 1
    assert reviewed["source_mode"] == "SNAPSHOT"
    unreviewed = project_run(row(status="FAILED", error={"code": "X"}))
    assert (unreviewed["review"], unreviewed["evidence"], unreviewed["tools"]) == (None, None, None)
    assert unreviewed["costs"] == {"model_usd": None, "tool_usd": None}
    assert summarize([reviewed, unreviewed])["review_verdicts"] == {"NOT_REVIEWED": 1, "REJECT": 1}


def test_rejection_detail_is_kept_and_grouped():
    from pib.bootstrap.research_execution import output_rejection_reason

    failed = project_run(
        row(
            status="FAILED",
            error={"code": "RESEARCH_OUTPUT_INVALID", "category": "INVALID_STRUCTURED_OUTPUT"},
            last_event={
                "kind": "operation.completed",
                "operation_ref": f"{RUN}:research-action:2:propose",
            },
            rejection="briefing finding absent from outcome",
        )
    )
    assert failed["reason"]["detail"] == "briefing finding absent from outcome"
    assert failed["stage"] == "proposal"
    group = summarize([failed])["failure_groups"][0]
    assert group["detail"] == "briefing finding absent from outcome"
    # Fixed validator sentences are kept; anything that could carry content is not.
    assert output_rejection_reason(ValueError("briefing finding absent from outcome")) == (
        "briefing finding absent from outcome"
    )
    assert (
        output_rejection_reason(ValueError('claim "Python 3.14 is out" mismatch')) == "ValueError"
    )
    assert output_rejection_reason(KeyError("assessment:3")) == "KeyError"


def test_rejection_reason_for_schema_errors_keeps_paths_not_values():
    from pydantic import BaseModel, ValidationError

    from pib.bootstrap.research_execution import output_rejection_reason

    class Finding(BaseModel):
        claim: str
        count: int

    try:
        Finding.model_validate({"claim": 7, "count": "secret text"})
    except ValidationError as error:
        reason = output_rejection_reason(error)
    assert reason.startswith("schema claim: string_type; count: int_parsing")
    assert "secret" not in reason
