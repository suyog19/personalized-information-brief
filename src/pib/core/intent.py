"""Shared semantic value types; neither Agent nor Runtime execution state."""

from typing import Self

from pydantic import model_validator

from pib.core.intent_semantics import Authority, Lifecycle, Polarity, Strength, UncertaintyKind
from pib.core.types import Contract, Reference, Text


class Meaning(Contract):
    """Interpretation retains original evidence via references, never replaces it."""

    text: Text
    authority: Authority
    evidence_refs: tuple[Reference, ...] = ()

    @model_validator(mode="after")
    def supported(self) -> Self:
        if self.authority != Authority.UNRESOLVED and not self.evidence_refs:
            raise ValueError("resolved meaning requires evidence")
        return self


class Requirement(Contract):
    meaning: Meaning
    strength: Strength
    polarity: Polarity
    condition: Meaning | None = None


class UnresolvedItem(Contract):
    item_ref: Reference
    target: Text
    classification: UncertaintyKind
    reason: Text
    evidence_refs: tuple[Reference, ...] = ()


class IntentSemanticPayload(Contract):
    goal: Meaning | None = None
    subjects: tuple[Meaning, ...] = ()
    requirements: tuple[Requirement, ...] = ()
    source_requirements: tuple[Requirement, ...] = ()
    geography: Meaning | None = None
    temporal_scope: Meaning | None = None
    lifecycle: Lifecycle = Lifecycle.UNRESOLVED
    lifecycle_basis: Meaning | None = None
    cadence: Meaning | None = None
    delivery: Meaning | None = None
    unresolved_items: tuple[UnresolvedItem, ...] = ()

    @model_validator(mode="after")
    def lifecycle_provenance(self) -> Self:
        if self.lifecycle != Lifecycle.UNRESOLVED and self.lifecycle_basis is None:
            raise ValueError("resolved lifecycle requires provenance")
        return self
