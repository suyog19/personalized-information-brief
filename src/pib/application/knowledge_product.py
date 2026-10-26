"""Owner-facing projection and durable correction submission, without source evidence."""

from collections.abc import Awaitable, Callable
from dataclasses import asdict
from typing import Any

from pydantic import Field, StrictBool

from pib.application.knowledge_capability import AuthorizedKnowledgeCapability
from pib.application.models import ProductError
from pib.core.types import Contract, NonNegativeInt, VersionEnvelope
from pib.identity.models import Principal
from pib.memory.user_knowledge import KnowledgeConflict
from pib.runtime.models import ResourceLimits, RunRequest, StartRequest
from pib.runtime.policy import fingerprint
from pib.runtime.ports import AgentRuntimePort


class OwnerMutation(Contract):
    expected_generation: NonNegativeInt
    idempotency_key: str = Field(min_length=1, max_length=160, pattern=r"\S")


class ControlMutation(OwnerMutation):
    learning_enabled: StrictBool
    personalization_enabled: StrictBool


class CorrectionMutation(OwnerMutation):
    statement: str = Field(min_length=1, max_length=8000, pattern=r"\S")


class DeleteMutation(OwnerMutation):
    narrative_id: str = Field(min_length=1, max_length=160, pattern=r"\S")


class KnowledgeProduct:
    def __init__(
        self,
        capability: AuthorizedKnowledgeCapability,
        runtime: AgentRuntimePort,
        versions: VersionEnvelope,
        limits: ResourceLimits,
    ) -> None:
        self.capability, self.runtime, self.versions, self.limits = (
            capability,
            runtime,
            versions,
            limits,
        )
        self.version_resolver: Callable[[], Awaitable[VersionEnvelope]] | None = None

    async def view(self, principal: Principal) -> dict[str, Any]:
        # Management remains visible while either control is disabled.
        repo = self.capability.service.repository
        before = await repo.generation(principal)
        narratives = await self.capability.list_active(principal)
        controls = await repo.controls(principal)
        if before != await repo.generation(principal):
            raise KnowledgeConflict("Knowledge changed during read")
        return {
            "status": "AVAILABLE" if narratives else "EMPTY",
            "generation": before,
            "controls": asdict(controls),
            "narratives": [
                {
                    "id": n.id,
                    "version": n.version,
                    "prose": n.prose,
                    "basis": n.basis,
                    "applicability": n.applicability,
                }
                for n in narratives
            ],
        }

    async def correct(self, principal: Principal, command: CorrectionMutation) -> dict[str, Any]:
        await self.capability._authorize(principal, "pii.knowledge.manage", "knowledge:owner")
        identity = "knowledge-correction:" + fingerprint(
            [principal.model_dump(), command.idempotency_key]
        )
        snapshot = await self.runtime.start(
            StartRequest(
                agent_run_id=identity,
                principal=principal,
                agent_definition="knowledge-learning-v0.1",
                idempotency_key="correction",
                versions=await self.version_resolver() if self.version_resolver else self.versions,
                limits=self.limits,
                input={
                    "mode": "CORRECTION",
                    "event_ref": identity,
                    "statement": command.statement,
                    "expected_generation": command.expected_generation,
                },
            )
        )
        return {"id": identity, "status": snapshot.status}

    async def correction_status(self, principal: Principal, identity: str) -> dict[str, Any]:
        await self.capability._authorize(principal, "pii.knowledge.manage", "knowledge:owner")
        snapshot = await self.runtime.status(RunRequest(principal=principal, agent_run_id=identity))
        if not identity.startswith("knowledge-correction:"):
            raise ProductError("NOT_FOUND")
        outcome = (
            snapshot.result_ref.removeprefix("knowledge-management:")
            if snapshot.result_ref
            else None
        )
        return {"id": identity, "status": snapshot.status, "outcome": outcome}
