"""Deterministic authority result: separate from proposals and persistence mechanics."""

from pib.core.types import Contract, PositiveInt, Reference


class CanonicalReceipt(Contract):
    canonical_ref: Reference
    version: PositiveInt
    operation_ref: Reference


# The proposal validation/commit port is introduced with the actual canonical
# boundary, not a generic repository method that could bypass validation.
