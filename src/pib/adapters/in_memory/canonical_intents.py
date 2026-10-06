"""Atomic process-local canonical acceptance repository.

One lock protects comparison and one state-root replacement publishes both the
immutable history and operation outcome. No await or callback after publication.
This adapter is deliberately not durable across process termination.
"""

import hashlib
import json
from dataclasses import dataclass
from threading import Lock

from pib.core.canonicalization import (
    CanonicalCommit,
    CanonicalIntent,
    CanonicalizationCode,
    CanonicalizationResult,
    CanonicalReceipt,
)
from pib.core.errors import ControlError, ErrorCategory, PortError
from pib.identity.models import Principal

Scope = tuple[str | None, str, str]


@dataclass(frozen=True)
class _Operation:
    fingerprint: str
    receipt: CanonicalReceipt


@dataclass(frozen=True)
class _History:
    versions: tuple[CanonicalIntent, ...]
    operations: dict[str, _Operation]


class InMemoryCanonicalIntentRepository:
    def __init__(self) -> None:
        self._lock = Lock()
        self._state: dict[Scope, _History] = {}

    def _before_publish(self, stage: str) -> None:
        """Failure-injection seam; stages remain invisible outside the lock."""

    async def lookup_operation(
        self,
        principal: Principal,
        conversation_id: str,
        idempotency_key: str,
        request_fingerprint: str,
    ) -> CanonicalizationResult | None:
        with self._lock:
            history = self._state.get((principal.tenant_id, principal.user_id, conversation_id))
            previous = history.operations.get(idempotency_key) if history else None
            if previous is None:
                return None
            if previous.fingerprint != request_fingerprint:
                raise PortError(
                    ControlError(
                        category=ErrorCategory.CONCURRENCY_CONFLICT,
                        code=CanonicalizationCode.IDEMPOTENCY_CONFLICT,
                    )
                )
            return CanonicalizationResult(receipt=previous.receipt, replayed=True)

    async def commit_next(self, command: CanonicalCommit) -> CanonicalizationResult:
        command = CanonicalCommit.model_validate_json(command.model_dump_json())
        candidate = command.accepted
        scope = (
            candidate.committed_by.tenant_id,
            candidate.committed_by.user_id,
            candidate.conversation_id,
        )

        def fail(code: CanonicalizationCode, category: ErrorCategory) -> None:
            raise PortError(
                ControlError(category=category, code=code, operation_ref=candidate.operation_ref)
            )

        with self._lock:
            history = self._state.get(scope, _History((), {}))
            previous = history.operations.get(command.idempotency_key)
            if previous is not None:
                if previous.fingerprint != command.request_fingerprint:
                    fail(
                        CanonicalizationCode.IDEMPOTENCY_CONFLICT,
                        ErrorCategory.CONCURRENCY_CONFLICT,
                    )
                return CanonicalizationResult(receipt=previous.receipt, replayed=True)
            current = history.versions[-1].version if history.versions else None
            if current != command.expected_current_version:
                fail(
                    CanonicalizationCode.STALE_CANONICAL_VERSION, ErrorCategory.CONCURRENCY_CONFLICT
                )
            try:
                version = (current or 0) + 1
                canonical_ref = (
                    "intent:"
                    + hashlib.sha256(
                        json.dumps(scope, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
                    ).hexdigest()
                )
                intent = CanonicalIntent(
                    **candidate.model_dump(), canonical_ref=canonical_ref, version=version
                )
                self._before_publish("version_staged")
                receipt = CanonicalReceipt(
                    canonical_ref=canonical_ref,
                    version=version,
                    operation_ref=candidate.operation_ref,
                )
                operations = {
                    **history.operations,
                    command.idempotency_key: _Operation(command.request_fingerprint, receipt),
                }
                self._before_publish("idempotency_staged")
                next_state = {
                    **self._state,
                    scope: _History((*history.versions, intent), operations),
                }
                result = CanonicalizationResult(receipt=receipt, replayed=False)
                self._before_publish("before_publish")
            except Exception:
                fail(
                    CanonicalizationCode.PERSISTENCE_UNAVAILABLE,
                    ErrorCategory.PERSISTENCE_UNAVAILABLE,
                )
                raise AssertionError("unreachable") from None
            self._state = next_state
            return result

    async def current(self, principal: Principal, conversation_id: str) -> CanonicalIntent | None:
        with self._lock:
            history = self._state.get((principal.tenant_id, principal.user_id, conversation_id))
            return history.versions[-1] if history and history.versions else None

    async def get_version(
        self, principal: Principal, conversation_id: str, version: int
    ) -> CanonicalIntent | None:
        with self._lock:
            history = self._state.get((principal.tenant_id, principal.user_id, conversation_id))
            if history and 1 <= version <= len(history.versions):
                return history.versions[version - 1]
            return None
