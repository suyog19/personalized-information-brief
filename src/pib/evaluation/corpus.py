import json
from enum import StrEnum
from pathlib import Path
from typing import Literal, Self

from pydantic import model_validator

from pib.core.types import Contract, Text


class Partition(StrEnum):
    DEVELOPMENT = "DEVELOPMENT"
    VALIDATION = "VALIDATION"
    HOLDOUT = "HOLDOUT"


class ConversationTurn(Contract):
    role: Literal["user", "assistant"]
    text: Text


class ScenarioContext(Contract):
    kind: Text
    fact: Text


TerminalClass = Literal["PROPOSAL_READY", "NEEDS_USER_INPUT", "CANNOT_FAITHFULLY_RESOLVE"]
ClarificationExpectation = Literal[
    "NONE", "REQUIRED", "OPTIONAL_HIGH_VALUE", "CONDITIONAL_CONFIRMATION"
]


class AcceptableOutcome(Contract):
    terminal_class: TerminalClass
    clarification: ClarificationExpectation
    semantic_conditions: tuple[Text, ...]
    require_skip: bool = False

    @model_validator(mode="after")
    def bounded(self) -> Self:
        if not self.semantic_conditions:
            raise ValueError("each outcome requires semantic conditions")
        if self.require_skip and self.terminal_class != "NEEDS_USER_INPUT":
            raise ValueError("skip applies only to a clarification")
        if self.terminal_class == "NEEDS_USER_INPUT" and self.clarification == "NONE":
            raise ValueError("waiting requires a clarification contract")
        return self


class ScenarioPolicy(Contract):
    consequence_confirmation_rules: tuple[Text, ...] = ()


class Scenario(Contract):
    corpus_version: Literal["v0.1", "v0.2"] = "v0.1"
    scenario_id: Text
    partition: Partition
    domain: Text
    interaction_type: Text
    realistic_messy: bool
    input: Text
    prior_conversation: tuple[ConversationTurn, ...]
    authorized_context: tuple[ScenarioContext, ...]
    must_preserve: tuple[Text, ...]
    must_not_infer: tuple[Text, ...]
    expected_clarification: ClarificationExpectation | None = None
    acceptable_uncertainty: tuple[Text, ...]
    material_authority_rules: tuple[Text, ...]
    expected_terminal_class: TerminalClass | None = None
    acceptable_outcomes: tuple[AcceptableOutcome, ...] = ()
    policy: ScenarioPolicy = ScenarioPolicy()
    severity_if_violated: Literal["CRITICAL", "HIGH", "MEDIUM"]
    tags: tuple[Text, ...]

    @model_validator(mode="after")
    def versioned_expectations(self) -> Self:
        legacy = (
            self.expected_terminal_class is not None and self.expected_clarification is not None
        )
        if self.corpus_version == "v0.1":
            if not legacy or self.acceptable_outcomes or self.policy.consequence_confirmation_rules:
                raise ValueError("v0.1 requires its frozen single expectation")
        elif (
            not self.acceptable_outcomes
            or self.expected_terminal_class is not None
            or self.expected_clarification is not None
        ):
            raise ValueError("v0.2 requires explicit outcomes, without legacy expectations")
        terminals = [o.terminal_class for o in self.acceptable_outcomes]
        if len(set(terminals)) != len(terminals):
            raise ValueError("one bounded contract per terminal class")
        if any(o.clarification == "CONDITIONAL_CONFIRMATION" for o in self.acceptable_outcomes):
            if not self.policy.consequence_confirmation_rules:
                raise ValueError("confirmation outcome requires supplied policy")
        return self

    def clarification_for(self, terminal: str | None) -> str:
        if self.corpus_version == "v0.1":
            return self.expected_clarification or "NONE"
        outcome = next((o for o in self.acceptable_outcomes if o.terminal_class == terminal), None)
        return outcome.clarification if outcome else self.acceptable_outcomes[0].clarification


def load_corpus(
    path: Path, partition: Partition = Partition.DEVELOPMENT, *, allow_holdout: bool = False
) -> tuple[Scenario, ...]:
    """Only materialize the selected partition; never expose skipped rows in errors.

    The mixed JSONL file must be decoded to read partition labels. HOLDOUT content
    is not returned, logged or validated during ordinary Development operations.
    """
    if partition == Partition.HOLDOUT and not allow_holdout:
        raise ValueError("HOLDOUT requires explicit milestone opt-in")
    scenarios: list[Scenario] = []
    seen: set[str] = set()
    with path.open(encoding="utf-8") as source:
        for line_number, line in enumerate(source, 1):
            try:
                raw = json.loads(line)
                if not isinstance(raw, dict) or raw.get("partition") not in set(Partition):
                    raise ValueError("invalid partition envelope")
                if raw["partition"] != partition:
                    continue
                scenario = Scenario.model_validate(raw)
                if scenario.scenario_id in seen:
                    raise ValueError("duplicate scenario id")
            except (ValueError, TypeError):
                raise ValueError(f"Invalid corpus row at line {line_number}") from None
            seen.add(scenario.scenario_id)
            scenarios.append(scenario)
    if not scenarios:
        raise ValueError(f"No scenarios in {partition}")
    return tuple(scenarios)
