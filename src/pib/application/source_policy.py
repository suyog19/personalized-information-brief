"""Source-policy commands and coherent readers; no model or financial operations."""

from collections.abc import Awaitable, Callable
from contextlib import AbstractContextManager
from datetime import UTC, datetime
from typing import Literal, Protocol

from pib.application.models import ProductError
from pib.application.provider_administration import is_admin
from pib.identity.models import Principal
from pib.runtime.policy import fingerprint
from pib.tools.source_policy import (
    GrantVersion,
    PolicyConflict,
    PolicyState,
    PolicyTransition,
    PolicyUnavailable,
    SourcePolicy,
    SourcePolicyAuthority,
)


class SourcePolicyRepository(Protocol):
    async def programme_matches(self, authority: SourcePolicyAuthority) -> bool: ...
    async def stage(self, policy: SourcePolicy) -> None: ...
    async def staged(self, policy_id: str, revision: int) -> SourcePolicy | None: ...
    async def current(self, programme_ref: str) -> PolicyState | None: ...
    async def transition(self, transition_id: str) -> PolicyTransition | None: ...
    async def commit(self, transition: PolicyTransition) -> None: ...
    async def archived(self, rights_ref: str) -> GrantVersion | None: ...
    async def command(self, command_key: str) -> PolicyTransition | None: ...


class SourcePolicyWitness(Protocol):
    def guard(self, *, exclusive: bool = False) -> AbstractContextManager[None]: ...
    def verify(self, state: PolicyState | None, authority: SourcePolicyAuthority) -> None: ...
    def pending(self) -> PolicyTransition | None: ...
    def prepare(self, transition: PolicyTransition) -> None: ...
    def committed(self, transition: PolicyTransition) -> None: ...
    def history(self) -> tuple[PolicyTransition, ...]: ...
    def state(self) -> PolicyState | None: ...
    def archived(self, rights_ref: str) -> GrantVersion: ...
    def archived_key(self, key: str) -> GrantVersion: ...


class SourcePolicyService:
    def __init__(
        self,
        repository: SourcePolicyRepository,
        witness: SourcePolicyWitness,
        authority: SourcePolicyAuthority,
        recovery_check: Callable[[], Awaitable[bool]] | None = None,
    ) -> None:
        self.repository, self.witness, self.authority = repository, witness, authority
        self.recovery_check = recovery_check

    def authorize(self, principal: Principal) -> None:
        if not is_admin(principal) or principal.tenant_id != self.authority.tenant_id:
            raise ProductError("NOT_FOUND")

    async def stage(self, principal: Principal, policy: SourcePolicy) -> str:
        self.authorize(principal)
        policy = SourcePolicy.model_validate_json(policy.model_dump_json())
        if not await self.repository.programme_matches(self.authority):
            raise PolicyUnavailable("Original programme authority unavailable")
        await self.repository.stage(policy)
        return policy.digest

    async def read(self) -> PolicyState | None:
        """Always check the external catalogue, even when the database row is absent."""
        try:
            with self.witness.guard():
                state = await self.repository.current(self.authority.programme_ref)
                self.witness.verify(state, self.authority)
                if not await self.repository.programme_matches(self.authority):
                    raise PolicyUnavailable("Original programme differs")
                return state
        except (OSError, ValueError) as error:
            raise PolicyUnavailable("Source-policy authority unavailable") from error

    async def change(
        self,
        principal: Principal,
        *,
        kind: Literal["ENROLL", "ACTIVATE", "REVOKE"],
        expected_epoch: int,
        idempotency_key: str,
        reason: str,
        approval_ref: str = "",
        policy: SourcePolicy | None = None,
        revoke: tuple[str, ...] = (),
        restriction_change: bool = False,
    ) -> PolicyTransition:
        """Called only by a coordinator with write access to the protected witness."""
        self.authorize(principal)
        if kind not in {"ENROLL", "ACTIVATE", "REVOKE"} or not idempotency_key.strip():
            raise ValueError("Invalid source-policy command")
        approval = approval_ref or (self.authority.approval_ref if kind == "ENROLL" else "")
        if not approval.strip() or len(approval) > 512:
            raise ValueError("Explicit source-policy approval reference required")
        if policy is not None:
            policy = SourcePolicy.model_validate_json(policy.model_dump_json())
        request = {
            "authority": self.authority.model_dump(mode="json"),
            "kind": kind,
            "expected_epoch": expected_epoch,
            "key": idempotency_key,
            "policy": policy.model_dump(mode="json") if policy else None,
            "revoke": sorted(set(revoke)),
            "restriction_change": restriction_change,
            "reason": reason,
            "source_approval_ref": approval,
            "actor": principal.user_id,
        }
        transition_id = fingerprint(request)
        command_key = fingerprint(
            [self.authority.model_dump(mode="json"), principal.user_id, idempotency_key]
        )
        with self.witness.guard(exclusive=True):
            pending = self.witness.pending()
            if pending is not None:
                raise PolicyUnavailable("Pending transition requires explicit reconciliation")
            old = await self.repository.current(self.authority.programme_ref)
            self.witness.verify(old, self.authority)
            if not await self.repository.programme_matches(self.authority):
                raise PolicyUnavailable("Original programme unavailable")
            prior = await self.repository.command(command_key)
            if prior is not None:
                if prior.state.transition_id != transition_id:
                    raise PolicyConflict("Idempotency key reused with changed content")
                return prior
            if (old.epoch if old else 0) != expected_epoch:
                raise PolicyConflict("Stale source-policy epoch")
            if (kind == "ENROLL") != (old is None):
                raise PolicyConflict("Enrollment cannot replace a binding")
            target = policy or (old.policy if old else None)
            if target is None:
                raise ValueError("Policy required")
            if kind == "REVOKE":
                if not revoke or policy is not None or old is None:
                    raise ValueError("Revocation requires exact archived rights references")
                for ref in revoke:
                    if await self.repository.archived(ref) is None:
                        raise PolicyUnavailable("Unknown grant version")
            elif revoke:
                raise ValueError("Use the explicit revocation command")
            if old and target.policy_id != old.policy.policy_id:
                raise PolicyConflict("Policy stream/revision differs")
            if old and not restriction_change and not old.policy.restrictions_preserved(target):
                raise PolicyConflict("Explicit restriction change required")
            if old is None:
                baseline = [r.version.grant.model_dump(mode="json") for r in target.rules]
                if fingerprint(baseline) != self.authority.baseline_digest or any(
                    not r.positive or not r.restrictions for r in target.rules
                ):
                    raise PolicyConflict("Enrollment must exactly import original source authority")
            if kind == "ENROLL":
                await self.repository.stage(target)
            elif kind == "ACTIVATE":
                staged = await self.repository.staged(target.policy_id, target.revision)
                if staged != target:
                    raise PolicyConflict("Activation requires the exact already-staged revision")
            state = PolicyState(
                authority=self.authority,
                epoch=expected_epoch + 1,
                policy=target,
                revoked=tuple(sorted(set((old.revoked if old else ()) + revoke))),
                transition_id=transition_id,
            )
            transition = PolicyTransition(
                command_key=command_key,
                kind=kind,
                previous_digest=old.digest if old else None,
                state=state,
                actor=principal.user_id,
                tenant_id=principal.tenant_id,
                approval_ref=approval,
                reason=reason,
                restriction_change=restriction_change,
                created_at=datetime.now(UTC),
            )
            self.witness.prepare(transition)
            await self.repository.commit(transition)
            await self._finish(transition)
            return transition

    async def _finish(self, transition: PolicyTransition) -> None:
        receipt = await self.repository.transition(transition.state.transition_id)
        current = await self.repository.current(self.authority.programme_ref)
        if receipt != transition or current != transition.state:
            raise PolicyUnavailable("Source-policy commit unconfirmed")
        self.witness.committed(transition)

    async def reconcile(self, principal: Principal) -> None:
        """Forward-only recovery. Never changes operation identities or charge ledgers."""
        self.authorize(principal)
        if self.recovery_check is None or not await self.recovery_check():
            raise PolicyUnavailable("Independent restore/financial acceptance required")
        with self.witness.guard(exclusive=True):
            pending = self.witness.pending()
            history = self.witness.history()
            if not history and pending is None:
                raise PolicyUnavailable("No independently retained transition")
            if any(t.state.authority != self.authority for t in history) or (
                pending is not None and pending.state.authority != self.authority
            ):
                raise PolicyUnavailable("Reconciliation authority differs")
            if not await self.repository.programme_matches(self.authority):
                raise PolicyUnavailable("Financial/programme recovery required separately")
            for transition in history:
                await self.repository.stage(transition.state.policy)
                await self.repository.commit(transition)
            if pending is not None:
                await self.repository.stage(pending.state.policy)
                await self.repository.commit(pending)
                await self._finish(pending)
            current = await self.repository.current(self.authority.programme_ref)
            self.witness.verify(current, self.authority)


class SourcePolicyAccess:
    """Read-only live authority from the independent witness, not a process cache."""

    def __init__(self, service: SourcePolicyService) -> None:
        self.service = service

    def state(self) -> PolicyState | None:
        with self.service.witness.guard():
            return self.service.witness.state()

    def archived(self, rights_ref: str) -> GrantVersion:
        with self.service.witness.guard():
            state = self.service.witness.state()
            if state is None:
                raise PolicyUnavailable("No enrolled grant archive")
            return self.service.witness.archived(rights_ref)

    async def verify(self) -> PolicyState | None:
        return await self.service.read()

    def scope_versions(self, keys: tuple[str, ...]) -> tuple[GrantVersion, ...]:
        """Exact metadata for an already admitted model action, never fresh permission."""
        with self.service.witness.guard():
            if self.service.witness.state() is None:
                raise PolicyUnavailable("No enrolled grant archive")
            return tuple(self.service.witness.archived_key(key) for key in keys)
