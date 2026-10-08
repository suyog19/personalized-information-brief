"""Owner-scoped user-knowledge foundation, without semantic learning decisions.

The adapter is process-local test infrastructure, NOT the durable production store.
It preserves consent, version fences, replay and deletion barriers atomically.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from threading import Lock
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pib.memory.knowledge_changes import KnowledgeChange

from pib.identity.models import Principal


@dataclass(frozen=True)
class Narrative:
    id: str
    version: int
    prose: str
    basis: str = "EXPLICIT"
    applicability: str = ""
    evidence_refs: tuple[str, ...] = ()
    lifecycle: str = "ACTIVE"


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
        self._receipts: dict[tuple[str | None, str, str], tuple[str, tuple[str, int]]] = {}
        self._batch_receipts: dict[
            tuple[str | None, str, str], tuple[str, tuple[tuple[str, int], ...], str]
        ] = {}
        self._history: dict[tuple[str | None, str], list[tuple[datetime, Narrative]]] = {}
        self._deleted: dict[tuple[str | None, str], set[str]] = {}
        self._evidence: dict[tuple[str | None, str, str], datetime | None] = {}
        self._source_cutoffs: dict[tuple[str | None, str], datetime] = {}
        self._checkpoints: dict[tuple[str | None, str], str] = {}
        self._management: dict[tuple[str | None, str, str], tuple[str, int]] = {}

    @staticmethod
    def _scope(principal: Principal) -> tuple[str | None, str]:
        return (principal.tenant_id, principal.user_id)

    def _owner_mutation(
        self,
        scope: tuple[str | None, str],
        expected: int | None,
        key: str | None,
        payload: list[object],
    ) -> bool:
        from pib.runtime.policy import fingerprint

        if expected is None and key is None:
            return False
        if expected is None or not key:
            raise ValueError("Generation and idempotency key required together")
        identity = (*scope, "owner:" + fingerprint(key))
        digest = fingerprint([payload, expected])
        if previous := self._management.get(identity):
            if previous[0] != digest:
                raise KnowledgeConflict("Owner operation idempotency conflict")
            return True
        if self._revisions.get(scope, 0) != expected:
            raise KnowledgeConflict("Stale knowledge generation")
        self._management[identity] = (digest, expected + 1)
        return False

    async def controls(self, principal: Principal) -> KnowledgeControls:
        with self._lock:
            return self._controls.get(self._scope(principal), KnowledgeControls())

    async def set_controls(
        self,
        principal: Principal,
        *,
        learning: bool,
        personalization: bool,
        expected_generation: int | None = None,
        idempotency_key: str | None = None,
    ) -> KnowledgeControls:
        with self._lock:
            scope = self._scope(principal)
            if self._owner_mutation(
                scope, expected_generation, idempotency_key, ["controls", learning, personalization]
            ):
                return self._controls.get(scope, KnowledgeControls())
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
        self,
        principal: Principal,
        *,
        narrative_id: str,
        prose: str,
        expected_version: int | None,
        idempotency_key: str,
        basis: str = "EXPLICIT",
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
        from pib.runtime.policy import fingerprint as digest

        fingerprint = digest([narrative_id, prose, expected_version, basis, expected_generation])
        with self._lock:
            if not self._controls.get(scope, KnowledgeControls()).learning_enabled:
                raise KnowledgeDenied("Learning consent unavailable")
            previous = self._receipts.get(receipt_key)
            if previous:
                if previous[0] != fingerprint:
                    raise KnowledgeConflict("Idempotency conflict")
                old_id, old_version = previous[1]
                current = self._narratives.get(scope, {}).get(old_id)
                if current is None or current.version != old_version:
                    raise KnowledgeConflict("Receipt no longer current")
                return current
            current_generation = self._revisions.get(scope, 0)
            if expected_generation is not None and expected_generation != current_generation:
                raise KnowledgeConflict("Stale knowledge generation")
            existing = self._narratives.get(scope, {}).get(narrative_id)
            if narrative_id in self._deleted.get(scope, set()):
                raise KnowledgeConflict("Deleted narrative identity")
            if (existing.version if existing else None) != expected_version:
                raise KnowledgeConflict("Stale narrative revision")
            record = Narrative(narrative_id, (expected_version or 0) + 1, prose, basis)
            if existing:
                self._history.setdefault(scope, []).append((datetime.now(UTC), existing))
            self._narratives[scope] = {**self._narratives.get(scope, {}), narrative_id: record}
            self._revisions[scope] = current_generation + 1
            self._receipts[receipt_key] = (fingerprint, (record.id, record.version))
            return record

    async def delete(
        self,
        principal: Principal,
        narrative_id: str,
        *,
        expected_generation: int | None = None,
        idempotency_key: str | None = None,
    ) -> bool:
        with self._lock:
            scope = self._scope(principal)
            if self._owner_mutation(
                scope, expected_generation, idempotency_key, ["delete", narrative_id]
            ):
                return False
            existing = self._narratives.get(scope, {})
            found = narrative_id in existing
            self._narratives[scope] = {k: v for k, v in existing.items() if k != narrative_id}
            self._deleted.setdefault(scope, set()).add(narrative_id)
            self._source_cutoffs[scope] = datetime.now(UTC)
            for key in self._evidence:
                if key[:2] == scope:
                    self._evidence[key] = None
            self._history[scope] = [
                (t, n) for t, n in self._history.get(scope, []) if n.id != narrative_id
            ]
            self._batch_receipts = {k: v for k, v in self._batch_receipts.items() if k[:2] != scope}
            # Purge historical receipts that embed the deleted narrative's prose.
            self._receipts = {
                key: value
                for key, value in self._receipts.items()
                if key[:2] != scope or value[1][0] != narrative_id
            }
            # Even repeated deletions fence previously queued learning operations.
            self._revisions[scope] = self._revisions.get(scope, 0) + 1
            return found

    async def clear_all(
        self,
        principal: Principal,
        *,
        expected_generation: int | None = None,
        idempotency_key: str | None = None,
    ) -> None:
        with self._lock:
            scope = self._scope(principal)
            if self._owner_mutation(scope, expected_generation, idempotency_key, ["clear"]):
                return
            self._deleted.setdefault(scope, set()).update(self._narratives.get(scope, {}))
            self._source_cutoffs[scope] = datetime.now(UTC)
            for key in self._evidence:
                if key[:2] == scope:
                    self._evidence[key] = None
            self._deleted[scope].update(n.id for _, n in self._history.get(scope, []))
            self._history.pop(scope, None)
            self._batch_receipts = {k: v for k, v in self._batch_receipts.items() if k[:2] != scope}
            self._narratives.pop(scope, None)
            self._receipts = {
                key: value for key, value in self._receipts.items() if key[:2] != scope
            }
            self._revisions[scope] = self._revisions.get(scope, 0) + 1

    async def commit_batch(
        self,
        principal: Principal,
        *,
        changes: tuple[KnowledgeChange, ...],
        expected_generation: int,
        idempotency_key: str,
        explicit_authority: bool = False,
        reflection_checkpoint_ref: str | None = None,
        reflection_cursor_ref: str | None = None,
    ) -> tuple[Narrative, ...]:
        from dataclasses import asdict

        from pib.memory.knowledge_changes import apply_changes
        from pib.runtime.policy import fingerprint

        if not idempotency_key.strip():
            raise ValueError("Idempotency key required")
        digest = fingerprint(
            [asdict(c) for c in changes]
            + [
                expected_generation,
                explicit_authority,
                reflection_checkpoint_ref,
                reflection_cursor_ref,
            ]
        )
        scope = self._scope(principal)
        with self._lock:
            if (
                not explicit_authority
                and not self._controls.get(scope, KnowledgeControls()).learning_enabled
            ):
                raise KnowledgeDenied("Learning consent unavailable")
            previous = self._batch_receipts.get((*scope, idempotency_key))
            current = self._narratives.get(scope, {})
            if previous:
                if previous[0] != digest or any(
                    current.get(ref) is None or current[ref].version != version
                    for ref, version in previous[1]
                ):
                    raise KnowledgeConflict("Receipt no longer current")
                return tuple(current[ref] for ref, _ in previous[1])
            if expected_generation != self._revisions.get(scope, 0):
                raise KnowledgeConflict("Stale knowledge generation")
            if (
                reflection_cursor_ref is not None
                and self._checkpoints.get(scope) != reflection_checkpoint_ref
            ):
                raise KnowledgeConflict("Stale reflection checkpoint")
            if any(n.id in self._deleted.get(scope, set()) for c in changes for n in c.proposed):
                raise KnowledgeConflict("Deleted narrative identity")
            next_state, outputs, history = apply_changes(current, changes)
            for ref in {r for c in changes for n in c.proposed for r in n.evidence_refs}:
                expiry = self._evidence.get((*scope, ref))
                if expiry is None or expiry <= datetime.now(UTC):
                    raise KnowledgeDenied("Learning evidence unavailable")
            if explicit_authority:
                self._source_cutoffs[scope] = datetime.now(UTC)
                for key in self._evidence:
                    if key[:2] == scope:
                        self._evidence[key] = None
            # Retired/replaced identities remain reserved without storing prose.
            self._deleted.setdefault(scope, set()).update(
                n.id for n in history if n.id not in next_state
            )
            self._history.setdefault(scope, []).extend((datetime.now(UTC), n) for n in history)
            self._narratives[scope] = next_state
            if reflection_cursor_ref is not None:
                self._checkpoints[scope] = reflection_cursor_ref
            if changes or explicit_authority:
                self._revisions[scope] = expected_generation + 1
            self._batch_receipts[(*scope, idempotency_key)] = (
                digest,
                tuple((n.id, n.version) for n in outputs),
                "COMMITTED" if changes else "NO_CHANGE",
            )
            return outputs

    async def history(self, principal: Principal) -> tuple[Narrative, ...]:
        cutoff = datetime.now(UTC) - timedelta(days=30)
        with self._lock:
            scope = self._scope(principal)
            self._history[scope] = [(t, n) for t, n in self._history.get(scope, []) if t > cutoff]
            return tuple(n for _, n in self._history[scope])

    async def batch_status(self, principal: Principal, key: str) -> str | None:
        with self._lock:
            receipt = self._batch_receipts.get((*self._scope(principal), key))
            return receipt[2] if receipt else None

    async def register_management(
        self, principal: Principal, key: str, digest: str, expected_generation: int
    ) -> int:
        with self._lock:
            scope = self._scope(principal)
            identity = (*scope, key)
            if previous := self._management.get(identity):
                if previous[0] != digest:
                    raise KnowledgeConflict("Management idempotency conflict")
                return previous[1]
            if self._revisions.get(scope, 0) != expected_generation:
                raise KnowledgeConflict("Stale knowledge generation")
            reserved = expected_generation + 1
            self._revisions[scope] = reserved
            self._source_cutoffs[scope] = datetime.now(UTC)
            for evidence_key in tuple(self._evidence):
                if evidence_key[:2] == scope:
                    self._evidence[evidence_key] = datetime.min.replace(tzinfo=UTC)
            self._management[identity] = (digest, reserved)
            return reserved

    async def batch_result(self, principal: Principal, key: str) -> tuple[Narrative, ...] | None:
        with self._lock:
            scope = self._scope(principal)
            receipt = self._batch_receipts.get((*scope, key))
            if receipt is None:
                return None
            current = self._narratives.get(scope, {})
            if any(
                current.get(ref) is None or current[ref].version != version
                for ref, version in receipt[1]
            ):
                raise KnowledgeConflict("Receipt no longer current")
            return tuple(current[ref] for ref, _ in receipt[1])

    async def admit_evidence(
        self,
        principal: Principal,
        ref: str,
        expires_at: datetime,
        source_occurred_at: datetime | None = None,
    ) -> None:
        """Test adapter hook for trusted, already sanitized evidence ingestion."""
        if expires_at.tzinfo is None:
            raise ValueError("Timezone required")
        with self._lock:
            scope = self._scope(principal)
            key = (*scope, ref)
            cutoff = self._source_cutoffs.get(scope)
            if cutoff is not None and (
                source_occurred_at is None
                or source_occurred_at.tzinfo is None
                or source_occurred_at <= cutoff
            ):
                raise KnowledgeDenied("Source predates deletion or correction")
            if not self._controls.get(scope, KnowledgeControls()).learning_enabled:
                raise KnowledgeDenied("Learning consent unavailable")
            if key in self._evidence and self._evidence[key] != expires_at:
                raise KnowledgeDenied("Evidence identity not reusable")
            self._evidence[key] = expires_at
