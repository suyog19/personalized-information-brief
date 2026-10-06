"""Shared v0.1 semantic primitives and bounded consumer contract checks.

These checks do not interpret text, match candidates, authorize revisions or commit
Intent. See docs/contracts/canonical-intent-semantics-v0.1.md for normative meaning.
"""

from dataclasses import dataclass
from enum import StrEnum
from typing import Literal

INTENT_SEMANTICS_VERSION: Literal["v0.1"] = "v0.1"


class Authority(StrEnum):
    CURRENT_USER = "CURRENT_USER"
    CURRENT_STRUCTURED_RESPONSE = "CURRENT_STRUCTURED_RESPONSE"
    EARLIER_USER = "EARLIER_USER"
    EXPLICIT_CONTEXT = "EXPLICIT_CONTEXT"
    INFERRED = "INFERRED"
    UNRESOLVED = "UNRESOLVED"


class Strength(StrEnum):
    REQUIRED = "REQUIRED"
    PREFERRED = "PREFERRED"
    ALLOWED = "ALLOWED"
    EXCLUSIVE = "EXCLUSIVE"


class Polarity(StrEnum):
    INCLUDE = "INCLUDE"
    EXCLUDE = "EXCLUDE"


class Lifecycle(StrEnum):
    ONE_SHOT = "ONE_SHOT"
    BOUNDED = "BOUNDED"
    RECURRING = "RECURRING"
    UNRESOLVED = "UNRESOLVED"


class UncertaintyKind(StrEnum):
    BLOCKING = "BLOCKING"
    MATERIAL_BUT_OPTIONAL = "MATERIAL_BUT_OPTIONAL"
    SAFE_TO_PRESERVE = "SAFE_TO_PRESERVE"


class SemanticContractViolation(ValueError):
    """A consumer attempted unsupported interpretation or semantic drift."""


@dataclass(frozen=True)
class RequirementEffect:
    """Effect of ONE requirement on an already determined satisfaction unit.

    Eligible here means this requirement does not disqualify the unit. It says nothing
    about other requirements. Ranking is permission, never a mandated scoring weight.
    """

    eligible: bool
    may_rank_higher: bool = False


def requirement_effect(
    strength: Strength,
    polarity: Polarity,
    *,
    matches: bool,
    applies: bool | None = True,
) -> RequirementEffect:
    """Apply typed semantics after matching/scope/condition have been established.

    Unknown applicability requires reassessment; this helper cannot parse conditions.
    REQUIRED matching can concern a collection/action, rather than each result item.
    """
    if polarity == Polarity.EXCLUDE and strength in (Strength.ALLOWED, Strength.EXCLUSIVE):
        raise SemanticContractViolation("undefined strength/polarity combination")
    if applies is None:
        raise SemanticContractViolation("condition applicability requires reassessment")
    if not applies:
        return RequirementEffect(eligible=True)
    satisfies = matches if polarity == Polarity.INCLUDE else not matches
    if strength in (Strength.REQUIRED, Strength.EXCLUSIVE):
        return RequirementEffect(eligible=satisfies)
    return RequirementEffect(
        eligible=True,
        may_rank_higher=strength == Strength.PREFERRED and satisfies,
    )


def require_supported_semantics_version(version: str) -> None:
    """No defaulting missing/unknown versions to current semantics."""
    if version != INTENT_SEMANTICS_VERSION:
        raise SemanticContractViolation("unsupported Intent semantics version")


def require_preserved_primitives(
    *,
    original_strength: Strength,
    consumed_strength: Strength,
    original_polarity: Polarity,
    consumed_polarity: Polarity,
    original_lifecycle: Lifecycle,
    consumed_lifecycle: Lifecycle,
) -> None:
    """Check operationalization of the same Intent, never an authorized revision."""
    if (original_strength, original_polarity, original_lifecycle) != (
        consumed_strength,
        consumed_polarity,
        consumed_lifecycle,
    ):
        raise SemanticContractViolation("consumer changed typed Intent semantics")


def require_no_weaker_authority_override(
    original: Authority, replacement: Authority, *, conflicts: bool
) -> None:
    """Reject known conflicting weaker evidence; passing is NOT revision authority.

    Caller establishes conflict and same scope. Equal-ranked conflicts still need
    semantic assessment, and all actual revisions belong to Responsibility #1.
    """
    precedence = list(Authority)
    if conflicts and precedence.index(replacement) > precedence.index(original):
        raise SemanticContractViolation("weaker evidence cannot override stronger meaning")


def require_preserved_uncertainty(
    classification: UncertaintyKind, *, retained: bool, guessed: bool = False
) -> None:
    """Check consumption without new resolution evidence; blocking always stops."""
    if guessed or not retained:
        raise SemanticContractViolation("consumer erased or guessed unresolved meaning")
    if classification == UncertaintyKind.BLOCKING:
        raise SemanticContractViolation("blocking semantics require reassessment")
