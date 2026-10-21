"""Explicit trusted specialization composition; no environment enablement or IAM grants."""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Protocol

from pib.core.errors import ErrorCategory
from pib.core.types import VersionEnvelope
from pib.identity.models import AuthorizationRequest, Principal
from pib.identity.ports import AuthorizationPort
from pib.runtime.models import RunStatus
from pib.runtime.policy import fail, fingerprint
from pib.runtime.records import AgentRunRecord, RuntimeOperationRecord
from pib.specialization import SpecializationCatalog
from pib.specialization.consumption import SpecializationSession

SessionResolver = Callable[[Principal, str], Awaitable[SpecializationSession | None]]


class SpecializationRunRepository(Protocol):
    async def get(self, principal: Principal, run_id: str) -> AgentRunRecord: ...

    async def operation(
        self, principal: Principal, run_id: str, operation_ref: str
    ) -> RuntimeOperationRecord | None: ...


def _admission_revision(record: AgentRunRecord) -> str:
    # Research history/evidence evolves inside an admitted investigation and must
    # not reset its skill pin. A new user turn in interactive intent is a distinct
    # meaning revision; retrieved context alone never changes that revision.
    semantic = record.working_state.get("semantic_input")
    user_turn = None
    if isinstance(semantic, dict):
        latest = semantic.get("latest_user_input")
        if isinstance(latest, dict):
            user_turn = latest.get("evidence_ref")
    return fingerprint(
        {
            "run_ref": record.snapshot.agent_run_id,
            "conversation_ref": record.conversation_id,
            "agent_definition": record.agent_definition,
            "versions": record.snapshot.versions.model_dump(mode="json"),
            "created_at": record.created_at.isoformat(),
            "user_turn": user_turn,
            "explicit_revision": record.working_state.get("specialization_revision", "v0.1"),
        }
    )


@dataclass(frozen=True)
class SpecializationPolicy:
    """Code-owned instruction grants, separately admitted from actual operational rights.

    The application opts in explicitly. Catalog additions do not automatically add
    grants; approved identifiers can be supplied from trusted configuration without
    consumer-specific domain lists. Dynamic lifecycle controls remain in the catalog.
    """

    catalog: SpecializationCatalog
    granted_skill_ids: tuple[str, ...]
    approval_ref: str

    def __post_init__(self) -> None:
        if not self.approval_ref.strip() or len(self.approval_ref) > 512:
            raise ValueError("specialization needs an explicit bounded configuration approval")
        if (
            len(self.granted_skill_ids) > 64
            or len(set(self.granted_skill_ids)) != len(self.granted_skill_ids)
            or any(not item.strip() or len(item) > 64 for item in self.granted_skill_ids)
        ):
            raise ValueError("specialization grants must be distinct bounded identifiers")

    def versions(self, base: VersionEnvelope) -> VersionEnvelope:
        """Bind opt-in and instruction grants without pinning future active versions.

        Derived consumer envelopes can replace capability maps; the exact suffix
        remains the admission identity and makes this operation idempotent. A
        different policy cannot silently rebind an already attributed envelope.
        """
        identity = fingerprint(
            {
                "policy": "specialization-policy-v0.3",
                "approval_ref": self.approval_ref,
                "granted_skill_ids": sorted(self.granted_skill_ids),
            }
        )
        suffix = "+specialization-policy-v0.3:" + identity
        configuration = base.runtime_configuration
        prior = base.capability_versions.get("specialization-policy")
        if (prior is not None and prior != identity) or (
            "+specialization-policy-" in configuration and not configuration.endswith(suffix)
        ):
            raise ValueError("specialization policy differs from the versioned admission")
        return base.model_copy(
            update={
                "runtime_configuration": configuration
                if configuration.endswith(suffix)
                else configuration + suffix,
                "capability_versions": {
                    **base.capability_versions,
                    "specialization": "v0.3",
                    "specialization-consumption": "v0.3",
                    "specialization-policy": identity,
                },
            }
        )

    def resolver(
        self, repository: SpecializationRunRepository, authorization: AuthorizationPort
    ) -> SessionResolver:
        async def resolve(principal: Principal, run_id: str) -> SpecializationSession:
            admitted = await repository.get(principal, run_id)
            if self.versions(admitted.snapshot.versions) != admitted.snapshot.versions:
                raise fail(ErrorCategory.AUTHORIZATION_DENIED, "SPECIALIZATION_POLICY_NOT_ADMITTED")
            revision = _admission_revision(admitted)

            async def check() -> None:
                current = await repository.get(principal, run_id)
                decision = await authorization.authorize(
                    AuthorizationRequest(
                        principal=principal, action="pii.runtime.recover", resource_ref=run_id
                    )
                )
                if (
                    not decision.allowed
                    or current.principal != principal
                    or current.snapshot.agent_run_id != run_id
                    or current.snapshot.status not in {RunStatus.CREATED, RunStatus.RUNNING}
                    or _admission_revision(current) != revision
                ):
                    raise fail(ErrorCategory.AUTHORIZATION_DENIED, "SPECIALIZATION_RUN_UNAVAILABLE")

            async def load(operation_ref: str) -> RuntimeOperationRecord | None:
                await check()
                return await repository.operation(principal, run_id, operation_ref)

            await check()
            return SpecializationSession(
                self.catalog,
                self.granted_skill_ids,
                context_ref="runtime:" + run_id,
                revision_ref=fingerprint([self.approval_ref, revision]),
                check=check,
                load_record=load,
            )

        return resolve
