"""Task-scoped advisory input shared by consumers; never canonical evidence."""

from dataclasses import asdict, dataclass
from typing import Any, Protocol

from pib.identity.models import Principal
from pib.memory.user_knowledge import Narrative


@dataclass(frozen=True)
class AdvisoryContext:
    task_ref: str
    purpose: str
    outcome: str
    narratives: tuple[Narrative, ...] = ()
    generation: int | None = None
    snapshot_ref: str | None = None
    max_items: int = 12
    max_chars: int = 16000

    def model_payload(self) -> dict[str, Any]:
        # Identity and task identifiers stay outside semantic model inputs.
        narratives = []
        for narrative in self.narratives:
            item = asdict(narrative)
            item["source_provenance_refs"] = item.pop("evidence_refs")
            narratives.append(item)
        return {
            "authority": "ADVISORY_ONLY",
            "purpose": self.purpose,
            "outcome": self.outcome,
            "snapshot_ref": self.snapshot_ref,
            "generation": self.generation,
            "budget": {"max_items": self.max_items, "max_chars": self.max_chars},
            "narratives": narratives,
        }


class PersonalizationPort(Protocol):
    async def retrieve(
        self, principal: Principal, task_ref: str, purpose: str
    ) -> AdvisoryContext: ...
    async def revalidate(self, principal: Principal, context: AdvisoryContext) -> bool: ...
