import json
from enum import StrEnum
from pathlib import Path
from typing import Literal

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


class Scenario(Contract):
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
    expected_clarification: Literal[
        "NONE", "REQUIRED", "OPTIONAL_HIGH_VALUE", "CONDITIONAL_CONFIRMATION"
    ]
    acceptable_uncertainty: tuple[Text, ...]
    material_authority_rules: tuple[Text, ...]
    expected_terminal_class: Literal[
        "PROPOSAL_READY", "NEEDS_USER_INPUT", "CANNOT_FAITHFULLY_RESOLVE"
    ]
    severity_if_violated: Literal["CRITICAL", "HIGH", "MEDIUM"]
    tags: tuple[Text, ...]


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
