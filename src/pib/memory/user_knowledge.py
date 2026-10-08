"""Owner-scoped user-knowledge foundation, without semantic learning decisions.

The adapter is process-local test infrastructure, NOT the durable production store.
It preserves consent, version fences, replay and deletion barriers atomically.
"""
from __future__ import annotations

from dataclasses import dataclass
from threading import Lock

from pib.identity.models import Principal


@dataclass(frozen=True)
class Narrative:
    id: str
    version: int
    prose: str
    basis: str = "EXPLICIT"


@dataclass(frozen=True)
class KnowledgeControls:
    learning_enabled: bool = False
    personalization_enabled: bool = False
    revision: int = 0


class KnowledgeConflict(Exception):
    """Concurrent change or incompatible idempotency-key reuse."""


class KnowledgeDenied(Exception):
    """Consent/retention boundary disallows the requested operation."""


class InMemoryUserKnowledgeRepository:
    """Small deterministic persistence seam; model judgments belong elsewhere.

    Separate storage keyed by (tenant_id, user_id); never trust a user ID from
    an LLM output. No history of deleted prose is retained in this adapter.
    """

    def __init__(self) -> None:
        self._lock = Lock()
        self._narratives: dict[tuple[str | None, str], dict[str, Narrative]] = {}
        self._controls: dict[tuple[str | None, str], KnowledgeControls] = {}
        self._revisions: dict[tuple[str | None, str], int] = {}
        self._receipts: dict[tuple[str | None, str, str], tuple[tuple, object]] = {}

    @staticmethod
    def _scope(principal: Principal) -> tuple[str | None, str]:
        return (principal.tenant_id, principal.user_id)

    async def controls(self, principal: Principal) -> KnowledgeControls:
        with self._lock:
            return self._controls.get(self._scope(principal), KnowledgeControls())

    async def set_controls(
        self, principal: Principal, *, learning: bool, personalization: bool,
    ) -> KnowledgeControls:
        with self._lock:
            scope = self._scope(principal)
            before = self._controls.get(scope, KnowledgeControls())
            after = KnowledgeControls(learning, personalization, before.revision + 1)
            self._controls[scope] = after
            self._revisions[scope] = self._revisions.get(scope, 0) + 1
            return after

    async def list_active(
        self, principal: Principal, *, for_personalization: bool = False
    ) -> tuple[Narrative, ...]:
        with self._lock:
            scope = self._scope(principal)
            controls = self._controls.get(scope, KnowledgeControls())
            if for_personalization and not controls.personalization_enabled:
                return ()
            return tuple(sorted(self._narratives.get(scope, {}).values(), key=lambda x: x.id))

    async def generation(self, principal: Principal) -> int:
        with self._lock:
            return self._revisions.get(self._scope(principal), 0)

    async def commit(
        self, principal: Principal, *, narrative_id: str, prose: str,
        expected_version: int | None, idempotency_key: str, basis: str = "EXPLICIT",
        expected_generation: int | None = None,
    ) -> Narrative:
        """Atomic owner-scoped create/update; no implicit semantic rewriting.

        Background writers must supply expected_generation to fence deletions
        and consent changes; no queued write may resurrect removed knowledge.
        """
        if not narrative_id.strip() or not prose.strip() or not idempotency_key.strip():
            raise ValueError("Narrative ID, prose and idempotency key are required")
        if basis not in {"EXPLICIT", "OBSERVED", "INFERRED", "MIXED"}:
            raise ValueError("Unsupported basis")
        scope = self._scope(principal)
        receipt_key = (*scope, idempotency_key)
        fingerprint = (narrative_id, prose, expected_version, basis, expected_generation)
        with self._lock:
            if not self._controls.get(scope, KnowledgeControls()).learning_enabled:
                raise KnowledgeDenied("Learning consent unavailable")
            previous = self._receipts.get(receipt_key)
            if previous:
                if previous[0] != fingerprint:
                    raise KnowledgeConflict("Idempotency conflict")
                return previous[1]  # type: ignore[return-value]
            current_generation = self._revisions.get(scope, 0)
            if expected_generation is not None and expected_generation != current_generation:
                raise KnowledgeConflict("Stale knowledge generation")
            existing = self._narratives.get(scope, {}).get(narrative_id)
            if (existing.version if existing else None) != expected_version:
                raise KnowledgeConflict("Stale narrative revision")
            record = Narrative(narrative_id, (expected_version or 0) + 1, prose, basis)
            self._narratives[scope] = {**self._narratives.get(scope, {}), narrative_id: record}
            self._revisions[scope] = current_generation + 1
            self._receipts[receipt_key] = (fingerprint, record)
            return record

    async def delete(self, principal: Principal, narrative_id: str) -> bool:
        with self._lock:
            scope = self._scope(principal)
            existing = self._narratives.get(scope, {})
            found = narrative_id in existing
            self._narratives[scope] = {k: v for k, v in existing.items() if k != narrative_id}
            # Purge historical receipts that embed the deleted narrative's prose.
            self._receipts = {
                key: value for key, value in self._receipts.items()
                if key[:2] != scope or value[1].id != narrative_id
            }
            # Even repeated deletions fence previously queued learning operations.
            self._revisions[scope] = self._revisions.get(scope, 0) + 1
            return found

    async def clear_all(self, principal: Principal) -> None:
        with self._lock:
            scope = self._scope(principal)
            self._narratives.pop(scope, None)
            self._receipts = {
                key: value for key, value in self._receipts.items() if key[:2] != scope
            }
            self._revisions[scope] = self._revisions.get(scope, 0) + 1
