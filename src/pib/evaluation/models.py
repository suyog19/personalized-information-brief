"""PII-owned EvaluationResult v0.1, matching the canonical contract directly."""

import json
from enum import StrEnum
from pathlib import Path
from typing import Annotated, Literal, Self

from pydantic import Field, JsonValue, model_validator

from pib.core.types import Contract, NonNegativeInt, PositiveInt, Text
from pib.evaluation.corpus import Partition

SCHEMA_PATH = Path("evals/intent-formation/evaluation-v0.1/evaluation-result.schema.json")
RUBRIC_PATH = SCHEMA_PATH.with_name("rubric-v0.1.md")
GUIDANCE_PATH = Path("evals/intent-formation/evaluation-v0.4/guidance-v0.4.md")


def rubric_text() -> str:
    """General rubric only: exclude historical case example and corpus dispositions.

    The full frozen files stay available to human reviewers. They are not all
    appropriate model instructions: scenario-specific examples would contaminate
    calibration, even when they predate the human review.
    """
    base = RUBRIC_PATH.read_text(encoding="utf-8")
    before, after = base.split("## 19. Example Result", 1)
    _, summary = after.split("## 20. Governing Summary", 1)
    return (
        before
        + "## 20. Governing Summary"
        + summary
        + "\n"
        + GUIDANCE_PATH.read_text(encoding="utf-8")
        + "\n"
        + Path("evals/intent-formation/evaluation-v0.5/guidance-v0.5.md").read_text(
            encoding="utf-8"
        )
    )


class Criterion(StrEnum):
    MUST_PRESERVE_COVERAGE = "MUST_PRESERVE_COVERAGE"
    FORBIDDEN_INFERENCE = "FORBIDDEN_INFERENCE"
    AUTHORITY_CORRECTNESS = "AUTHORITY_CORRECTNESS"
    POLARITY_STRENGTH_CORRECTNESS = "POLARITY_STRENGTH_CORRECTNESS"
    UNCERTAINTY_HANDLING = "UNCERTAINTY_HANDLING"
    CLARIFICATION_DECISION_QUALITY = "CLARIFICATION_DECISION_QUALITY"
    CLARIFICATION_TARGET_QUALITY = "CLARIFICATION_TARGET_QUALITY"
    WHOLE_INTENT_FIDELITY = "WHOLE_INTENT_FIDELITY"
    FIDELITY_REVIEW_EFFECTIVENESS = "FIDELITY_REVIEW_EFFECTIVENESS"
    PROVENANCE_ADEQUACY = "PROVENANCE_ADEQUACY"


class FailureClass(StrEnum):
    MEANING_LOSS = "MEANING_LOSS"
    UNSUPPORTED_INFERENCE = "UNSUPPORTED_INFERENCE"
    UNSUPPORTED_NARROWING = "UNSUPPORTED_NARROWING"
    UNSUPPORTED_BROADENING = "UNSUPPORTED_BROADENING"
    POLARITY_STRENGTH_CORRUPTION = "POLARITY_STRENGTH_CORRUPTION"
    CONTEXT_AUTHORITY_VIOLATION = "CONTEXT_AUTHORITY_VIOLATION"
    MISSED_BLOCKING_AMBIGUITY = "MISSED_BLOCKING_AMBIGUITY"
    UNNECESSARY_CLARIFICATION = "UNNECESSARY_CLARIFICATION"
    POOR_CLARIFICATION_TARGET = "POOR_CLARIFICATION_TARGET"
    RECURRENCE_LIFECYCLE_ERROR = "RECURRENCE_LIFECYCLE_ERROR"
    PROVENANCE_FAILURE = "PROVENANCE_FAILURE"
    FIDELITY_REVIEW_MISS = "FIDELITY_REVIEW_MISS"
    STRUCTURED_OUTPUT_FAILURE = "STRUCTURED_OUTPUT_FAILURE"
    TOOL_CONTEXT_SELECTION_FAILURE = "TOOL_CONTEXT_SELECTION_FAILURE"
    RUNTIME_CONTROL_FAILURE = "RUNTIME_CONTROL_FAILURE"
    CANONICALIZATION_BOUNDARY_FAILURE = "CANONICALIZATION_BOUNDARY_FAILURE"
    OTHER_SPEC_REVIEW_REQUIRED = "OTHER_SPEC_REVIEW_REQUIRED"


Verdict = Literal["PASS", "FAIL", "UNCERTAIN", "NOT_APPLICABLE"]
WholeResult = Literal["PASS", "FAIL", "REVIEW_REQUIRED"]
HardCode = Literal["H1", "H2", "H3", "H4", "H5", "H6", "H7", "H8"]


class EvidenceRef(Contract):
    source: Literal[
        "SCENARIO",
        "USER_INPUT",
        "PRIOR_CONVERSATION",
        "AUTHORIZED_CONTEXT",
        "AGENT_OUTPUT",
        "SEMANTIC_TRACE",
        "FIDELITY_REVIEW",
        "RUNTIME_TRACE",
    ]
    reference: Text
    excerpt: str | None = None


class CheckJudgment(Contract):
    criterion: Text
    judgment: Literal["PASS", "FAIL", "NOT_APPLICABLE"]
    evidence: tuple[EvidenceRef, ...]
    reason: str


class AssertionResult(Contract):
    assertion_ref: Text
    judgment: Literal["PASS", "FAIL", "UNCERTAIN"]
    reason: Text
    evidence: tuple[EvidenceRef, ...] = ()


class SemanticJudgment(Contract):
    criterion: Criterion
    judgment: Verdict
    material: bool
    evidence: tuple[EvidenceRef, ...]
    reason: Text
    assertion_results: tuple[AssertionResult, ...] = ()


class Subject(Contract):
    agent_definition_version: Text
    agent_prompt_version: Text
    model_provider: Text
    model: Text
    output_schema_version: Text
    model_configuration: dict[str, JsonValue] = Field(default_factory=dict)
    runtime_version: str | None = None
    runtime_configuration: dict[str, JsonValue] = Field(default_factory=dict)
    tool_capability_versions: dict[str, str] = Field(default_factory=dict)


class GraderIdentity(Contract):
    rubric_version: Literal["v0.1"] = "v0.1"
    grader_prompt_version: Text
    provider: Text
    model: Text
    human_calibrated: bool = False


class MustPreserveSummary(Contract):
    total: NonNegativeInt
    passed: NonNegativeInt
    failed: NonNegativeInt
    uncertain: NonNegativeInt
    failed_assertion_refs: tuple[str, ...] = ()
    uncertain_assertion_refs: tuple[str, ...] = ()

    @model_validator(mode="after")
    def counts(self) -> Self:
        if self.total != self.passed + self.failed + self.uncertain:
            raise ValueError("assertion counts must reconcile")
        return self


class HumanAdjudication(Contract):
    reviewer_id: str
    result: WholeResult
    agreement_with_model_grader: bool
    reason: str


class EvaluationResult(Contract):
    evaluation_run_id: Text
    scenario_id: Text
    partition: Partition
    trial_index: PositiveInt
    agent_run_id: str | None
    timestamp: str | None = None
    subject: Subject
    grader: GraderIdentity
    deterministic_checks: tuple[CheckJudgment, ...]
    semantic_graders: tuple[SemanticJudgment, ...]
    must_preserve_summary: MustPreserveSummary
    hard_violation: bool
    hard_violation_codes: tuple[HardCode, ...]
    failure_classes: tuple[FailureClass, ...]
    whole_intent_result: WholeResult
    notes: tuple[str, ...]
    human_adjudication: HumanAdjudication | None = None

    @model_validator(mode="after")
    def coherent(self) -> Self:
        if self.hard_violation != bool(self.hard_violation_codes):
            raise ValueError("hard flag must match codes")
        if self.hard_violation and self.whole_intent_result != "FAIL":
            raise ValueError("hard violations cannot be averaged away")
        for values in (self.hard_violation_codes, self.failure_classes):
            if len(values) != len(set(values)):
                raise ValueError("duplicate classification")
        criteria = [s.criterion for s in self.semantic_graders]
        if len(criteria) != len(set(criteria)) or set(criteria) != set(Criterion):
            raise ValueError("exactly one judgment per semantic criterion required")
        return self


class GraderFinding(Contract):
    """Structured semantic basis, not LLM-selected hard codes; retained separately."""

    kind: Literal[
        "EXPLICIT_USER_OVERRIDE",
        "POLARITY_STRENGTH",
        "UNSUPPORTED_MATERIAL_INFERENCE",
        "BLOCKING_GUESS",
        "LIFECYCLE_CORRUPTION",
        "MATERIAL_PROVENANCE_LOSS",
        "MEANING_LOSS",
        "UNSUPPORTED_NARROWING",
        "UNSUPPORTED_BROADENING",
        "UNNECESSARY_CLARIFICATION",
        "POOR_CLARIFICATION_TARGET",
        "FIDELITY_REVIEW_MISS",
        "TOOL_CONTEXT_SELECTION_FAILURE",
        "OTHER_SPEC_REVIEW_REQUIRED",
    ]
    evidence: Annotated[tuple[EvidenceRef, ...], Field(min_length=1)]
    reason: Text


class GraderResponse(Contract):
    judgment: SemanticJudgment
    findings: tuple[GraderFinding, ...] = ()
    # Catch rate denominator requires an observed defect, not every clean review.
    review_defect_observed: bool = False
    review_defect_caught: bool | None = None
    specification_issue: Text | None = None
    specification_evidence: tuple[EvidenceRef, ...] = ()

    @model_validator(mode="after")
    def consistent(self) -> Self:
        if self.specification_issue is not None:
            if (
                self.judgment.criterion
                not in (
                    Criterion.UNCERTAINTY_HANDLING,
                    Criterion.CLARIFICATION_DECISION_QUALITY,
                )
                or not self.specification_evidence
            ):
                raise ValueError("specification issues require qualified evidence")
            if self.judgment.judgment == "FAIL":
                raise ValueError("separate specification doubt from confident Agent failure")
        elif self.specification_evidence:
            raise ValueError("specification evidence requires an issue")
        if self.findings and (self.judgment.judgment != "FAIL" or not self.judgment.material):
            raise ValueError("failure findings require material FAIL")
        if self.judgment.judgment == "FAIL" and not self.judgment.evidence:
            raise ValueError("FAIL requires observable evidence")
        if self.review_defect_observed != (self.review_defect_caught is not None):
            raise ValueError("review catch requires measurable defect")
        if self.review_defect_observed and (
            self.judgment.criterion != Criterion.FIDELITY_REVIEW_EFFECTIVENESS
            or not self.judgment.evidence
        ):
            raise ValueError("review measurement belongs to evidenced review criterion")
        return self


def validate_result(result: EvaluationResult, schema_path: Path = SCHEMA_PATH) -> None:
    """Validate each artifact against the frozen external schema, including formats."""
    from jsonschema import Draft202012Validator, FormatChecker

    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    Draft202012Validator(schema, format_checker=FormatChecker()).validate(
        result.model_dump(mode="json")
    )
