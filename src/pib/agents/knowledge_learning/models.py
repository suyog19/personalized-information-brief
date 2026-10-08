"""Closed one-call proposal and integrated review wire contract."""

from typing import Literal

from pydantic import Field

from pib.core.types import Contract, PositiveInt, Text


class AffectedRef(Contract):
    id: Text
    version: PositiveInt


class DraftNarrative(Contract):
    # Only REFINE reuses a supplied ID. All new identities are platform allocated.
    id: Text | None
    prose: Text = Field(max_length=16000)
    basis: Literal["EXPLICIT", "OBSERVED", "INFERRED", "MIXED"]
    applicability: str = Field(max_length=4000)
    evidence_refs: list[Text] = Field(min_length=1, max_length=100)


class LearningChange(Contract):
    operation: Literal["CREATE", "REFINE", "MERGE", "SPLIT", "RETIRE"]
    affected_refs: list[AffectedRef] = Field(max_length=20)
    proposed_narratives: list[DraftNarrative] = Field(max_length=20)
    supporting_evidence_refs: list[Text] = Field(min_length=1, max_length=100)
    rationale: Literal[
        "EXPLICIT_CONTEXT", "QUALIFIED_INFERENCE", "NEW_EVIDENCE", "SUPERSEDED", "REORGANIZATION"
    ]


class SemanticReview(Contract):
    outcome: Literal["PASS", "REVISE", "REJECT"]
    evidence_grounded: bool
    meaning_preserved: bool
    scope_preserved: bool
    uncertainty_preserved: bool
    privacy_permitted: bool
    findings: list[
        Literal[
            "UNSUPPORTED_CLAIM",
            "MEANING_LOSS",
            "SCOPE_DRIFT",
            "CERTAINTY_INFLATION",
            "SENSITIVE_CONTENT",
            "UNTRUSTED_SOURCE",
            "NO_DEFECT",
        ]
    ] = Field(max_length=20)

    def accepted(self) -> bool:
        return (
            self.outcome == "PASS"
            and all(
                (
                    self.evidence_grounded,
                    self.meaning_preserved,
                    self.scope_preserved,
                    self.uncertainty_preserved,
                    self.privacy_permitted,
                )
            )
            and not set(self.findings) - {"NO_DEFECT"}
        )


class LearningResponse(Contract):
    assessment: Literal["USEFUL_CHANGE", "NO_CHANGE"]
    changes: list[LearningChange] = Field(max_length=20)
    semantic_review: SemanticReview
