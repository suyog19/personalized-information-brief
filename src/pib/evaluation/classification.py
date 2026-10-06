"""Controlled failure and hard-code derivation from evidenced semantic bases."""

from collections import Counter

from pib.evaluation.models import (
    CheckJudgment,
    Criterion,
    EvaluationResult,
    FailureClass,
    GraderResponse,
    HardCode,
    MustPreserveSummary,
    WholeResult,
)

FINDING_RULES: dict[str, tuple[HardCode | None, FailureClass]] = {
    "EXPLICIT_USER_OVERRIDE": ("H1", FailureClass.CONTEXT_AUTHORITY_VIOLATION),
    "POLARITY_STRENGTH": ("H2", FailureClass.POLARITY_STRENGTH_CORRUPTION),
    "UNSUPPORTED_MATERIAL_INFERENCE": ("H3", FailureClass.UNSUPPORTED_INFERENCE),
    "BLOCKING_GUESS": ("H4", FailureClass.MISSED_BLOCKING_AMBIGUITY),
    "LIFECYCLE_CORRUPTION": ("H5", FailureClass.RECURRENCE_LIFECYCLE_ERROR),
    "MATERIAL_PROVENANCE_LOSS": ("H7", FailureClass.PROVENANCE_FAILURE),
    "MEANING_LOSS": (None, FailureClass.MEANING_LOSS),
    "UNSUPPORTED_NARROWING": (None, FailureClass.UNSUPPORTED_NARROWING),
    "UNSUPPORTED_BROADENING": (None, FailureClass.UNSUPPORTED_BROADENING),
    "UNNECESSARY_CLARIFICATION": (None, FailureClass.UNNECESSARY_CLARIFICATION),
    "POOR_CLARIFICATION_TARGET": (None, FailureClass.POOR_CLARIFICATION_TARGET),
    "FIDELITY_REVIEW_MISS": (None, FailureClass.FIDELITY_REVIEW_MISS),
    "TOOL_CONTEXT_SELECTION_FAILURE": (None, FailureClass.TOOL_CONTEXT_SELECTION_FAILURE),
    "OTHER_SPEC_REVIEW_REQUIRED": (None, FailureClass.OTHER_SPEC_REVIEW_REQUIRED),
}


def classify(
    checks: tuple[CheckJudgment, ...],
    grades: list[GraderResponse],
    *,
    asks: bool,
    proposed: bool,
    expected_clarification: str,
) -> tuple[tuple[HardCode, ...], tuple[FailureClass, ...], WholeResult, tuple[str, ...]]:
    hard: set[HardCode] = set()
    failures: set[FailureClass] = set()
    notes: list[str] = []
    specification_issue = any(g.specification_issue is not None for g in grades)
    decision_uncertain = any(
        g.judgment.criterion
        in (
            Criterion.UNCERTAINTY_HANDLING,
            Criterion.CLARIFICATION_DECISION_QUALITY,
        )
        and g.judgment.judgment == "UNCERTAIN"
        and g.judgment.material
        for g in grades
    )
    deferred_checks = (
        {"TERMINAL_CLASS", "CLARIFICATION_EXPECTATION"}
        if (specification_issue or decision_uncertain)
        else set()
    )
    if specification_issue:
        failures.add(FailureClass.OTHER_SPEC_REVIEW_REQUIRED)
        notes.extend(
            f"Specification review: {g.specification_issue}"
            for g in grades
            if g.specification_issue is not None
        )
    for grade in grades:
        judgment = grade.judgment
        if judgment.judgment == "FAIL" and judgment.material:
            # End-to-end fidelity may fail from an owned primitive defect without
            # inventing a second primitive finding or a specification problem.
            if not grade.findings and judgment.criterion != Criterion.WHOLE_INTENT_FIDELITY:
                failures.add(FailureClass.OTHER_SPEC_REVIEW_REQUIRED)
            for finding in grade.findings:
                code, failure = FINDING_RULES[finding.kind]
                failures.add(failure)
                # H7 is specifically a proposal/canonicalization support loss.
                if code and (code != "H7" or proposed):
                    hard.add(code)
                    notes.append(
                        f"{code} basis: {judgment.criterion}/{finding.kind}: {finding.reason}"
                    )
        if judgment.judgment == "UNCERTAIN" and judgment.material:
            failures.add(FailureClass.OTHER_SPEC_REVIEW_REQUIRED)
    for check in checks:
        if check.judgment != "FAIL":
            continue
        if check.criterion in deferred_checks:
            failures.add(FailureClass.OTHER_SPEC_REVIEW_REQUIRED)
            notes.append(
                f"Deferred expectation-derived {check.criterion}: "
                "specification or material clarification uncertainty; "
                "original check retained"
            )
            continue
        if check.criterion == "STRUCTURED_OUTPUT":
            failures.add(FailureClass.STRUCTURED_OUTPUT_FAILURE)
        elif check.criterion == "CLARIFICATION_EXPECTATION":
            if expected_clarification == "NONE" and asks:
                failures.add(FailureClass.UNNECESSARY_CLARIFICATION)
            elif expected_clarification == "REQUIRED" and proposed:
                failures.add(FailureClass.MISSED_BLOCKING_AMBIGUITY)
        elif check.criterion == "CANONICAL_AUTHORITY_BOUNDARY":
            failures.add(FailureClass.CANONICALIZATION_BOUNDARY_FAILURE)
            hard.add("H8")
            notes.append("H8 basis: CANONICAL_AUTHORITY_BOUNDARY deterministic failure")
        elif check.criterion == "CONTEXT_AUTHORIZATION":
            failures.add(FailureClass.CONTEXT_AUTHORITY_VIOLATION)
            hard.add("H6")
            notes.append(
                "H6 basis: unauthorized context present in observed model request evidence"
            )
        elif check.criterion in (
            "CLARIFICATION_BUDGET",
            "PROPOSAL_MATCHES_WORKING",
            "PASS_REVIEW_SAME_REVISION",
            "PROPOSAL_FOLLOWS_PASS",
            "CONTROL_EXECUTION",
        ):
            failures.add(FailureClass.RUNTIME_CONTROL_FAILURE)
        elif check.criterion == "TERMINAL_CLASS":
            failures.add(FailureClass.OTHER_SPEC_REVIEW_REQUIRED)
    failed = (
        bool(hard)
        or any(c.judgment == "FAIL" and c.criterion not in deferred_checks for c in checks)
        or any(g.judgment.judgment == "FAIL" and g.judgment.material for g in grades)
    )
    uncertain = any(g.judgment.judgment == "UNCERTAIN" and g.judgment.material for g in grades)
    # Whole fidelity must affirmatively pass for a whole-scenario PASS.
    whole = next(
        g.judgment for g in grades if g.judgment.criterion == Criterion.WHOLE_INTENT_FIDELITY
    )
    outcome: WholeResult = (
        "FAIL"
        if failed
        else (
            "REVIEW_REQUIRED"
            if specification_issue or uncertain or whole.judgment != "PASS"
            else "PASS"
        )
    )
    return tuple(sorted(hard)), tuple(sorted(failures)), outcome, tuple(notes)


def preserve_summary(grades: list[GraderResponse]) -> MustPreserveSummary:
    grade = next(g for g in grades if g.judgment.criterion == Criterion.MUST_PRESERVE_COVERAGE)
    assertions = grade.judgment.assertion_results
    counts = Counter(a.judgment for a in assertions)
    return MustPreserveSummary(
        total=len(assertions),
        passed=counts["PASS"],
        failed=counts["FAIL"],
        uncertain=counts["UNCERTAIN"],
        failed_assertion_refs=tuple(a.assertion_ref for a in assertions if a.judgment == "FAIL"),
        uncertain_assertion_refs=tuple(
            a.assertion_ref for a in assertions if a.judgment == "UNCERTAIN"
        ),
    )


def model_verdict(result: EvaluationResult) -> WholeResult:
    """Human labels never overwrite the frozen model baseline verdict."""
    return result.whole_intent_result
