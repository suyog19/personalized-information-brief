"""Structural batch validation only; operation meaning is supplied by the learner."""

from dataclasses import dataclass, replace

from pib.memory.user_knowledge import KnowledgeConflict, Narrative


@dataclass(frozen=True)
class NarrativeRef:
    id: str
    version: int


@dataclass(frozen=True)
class KnowledgeChange:
    operation: str
    affected: tuple[NarrativeRef, ...] = ()
    proposed: tuple[Narrative, ...] = ()


def apply_changes(
    current: dict[str, Narrative], changes: tuple[KnowledgeChange, ...]
) -> tuple[dict[str, Narrative], tuple[Narrative, ...], tuple[Narrative, ...]]:
    """Validate the complete batch before publishing any state.

    The result contains next state, outputs and displaced historical versions.
    Cross-change overlap is rejected rather than guessing a semantic ordering.
    """
    if len(changes) > 20:
        raise ValueError("Batch limit exceeded")
    touched: set[str] = set()
    result = dict(current)
    outputs: list[Narrative] = []
    history: list[Narrative] = []
    for change in changes:
        count, out = len(change.affected), len(change.proposed)
        valid = {
            "CREATE": count == 0 and out == 1,
            "REFINE": count == 1 and out == 1,
            "MERGE": count >= 2 and out == 1,
            "SPLIT": count == 1 and out >= 2,
            "RETIRE": count >= 1 and out == 0,
        }
        if not valid.get(change.operation, False):
            raise ValueError("Invalid operation shape")
        inputs = {ref.id for ref in change.affected}
        ids = {item.id for item in change.proposed}
        if len(inputs) != count or len(ids) != out or touched & (inputs | ids):
            raise ValueError("Overlapping batch references")
        if change.operation == "REFINE" and ids != inputs:
            raise ValueError("REFINE must preserve identity")
        if change.operation in {"MERGE", "SPLIT"} and ids & inputs:
            raise ValueError("Replacement narratives require new identities")
        touched |= inputs | ids
        for ref in change.affected:
            old = current.get(ref.id)
            if old is None or old.version != ref.version or old.lifecycle != "ACTIVE":
                raise KnowledgeConflict("Stale narrative revision")
            history.append(old)
            result.pop(ref.id)
        for item in change.proposed:
            if (
                not item.id.strip()
                or not item.prose.strip()
                or len(item.prose) > 16000
                or item.basis not in {"EXPLICIT", "OBSERVED", "INFERRED", "MIXED"}
                or item.lifecycle != "ACTIVE"
                or len(item.evidence_refs) > 100
            ):
                raise ValueError("Invalid narrative")
            old = current.get(item.id)
            if old is not None and item.id not in inputs:
                raise KnowledgeConflict("Narrative already exists")
            version = old.version + 1 if old else 1
            record = replace(item, version=version)
            result[item.id] = record
            outputs.append(record)
    return result, tuple(outputs), tuple(history)
