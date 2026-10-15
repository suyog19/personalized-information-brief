"""Access/rights admission for reusable context, separate from current evidence."""

from typing import Protocol

from pib.core.errors import ErrorCategory, PortError
from pib.core.world import WorldQuery, WorldRevision
from pib.identity.models import AuthorizationRequest, Principal
from pib.identity.ports import AuthorizationPort
from pib.persistence.world import WorldRepository
from pib.runtime.policy import fail
from pib.tools.models import ToolRequest, ToolResponse


class WorldRights(Protocol):
    async def revalidate_evidence(self, principal: Principal, run_ref: str) -> None: ...


class WorldKnowledge:
    def __init__(
        self, repository: WorldRepository, authorization: AuthorizationPort, rights: WorldRights
    ) -> None:
        self.repository, self.authorization, self.rights = repository, authorization, rights

    async def revalidate(self, principal: Principal, context: tuple[WorldRevision, ...]) -> None:
        await self.repository.validate_context(principal, context)
        runs = sorted({ref for item in context for ref in item.source_run_refs})
        await self._check_runs(principal, tuple(runs))
        await self.repository.validate_context(principal, context)

    async def revalidate_run(self, principal: Principal, run_ref: str) -> None:
        await self._check_runs(principal, await self.repository.source_runs(principal, run_ref))

    async def _check_runs(self, principal: Principal, runs: tuple[str, ...]) -> None:
        for ref in runs:
            tracking = await self.repository.tracking_ref(principal, ref)
            decision = await self.authorization.authorize(
                AuthorizationRequest(
                    principal=principal, action="pii.context.read", resource_ref=tracking
                )
            )
            if not decision.allowed:
                raise fail(ErrorCategory.AUTHORIZATION_DENIED, "WORLD_CONTEXT_DENIED")
            await self.rights.revalidate_evidence(principal, ref)

    async def retrieve(
        self, principal: Principal, run_ref: str, query: WorldQuery
    ) -> tuple[WorldRevision, ...]:
        items = await self.repository.find(principal, query)
        allowed = []
        for item in items:
            try:
                await self.revalidate(principal, (item,))
            except PortError as error:
                if error.error.category == ErrorCategory.AUTHORIZATION_DENIED:
                    continue
                raise
            allowed.append(item)
        result = tuple(allowed)
        await self.repository.bind(principal, run_ref, result)
        return result


class WorldResearchTool:
    """Free, owner-bound local retrieval on the shared durable tool ledger."""

    def __init__(self, knowledge: WorldKnowledge, principal: Principal, run_ref: str):
        self.knowledge, self.principal, self.run_ref = knowledge, principal, run_ref

    async def execute(self, request: ToolRequest) -> ToolResponse:
        if (
            request.tool_name != "research.retrieve_knowledge"
            or request.information_boundary != "OWNER"
        ):
            raise ValueError("invalid world capability request")
        values = await self.knowledge.retrieve(
            self.principal, self.run_ref, WorldQuery.model_validate(request.arguments)
        )
        # The shared tool boundary caps the complete serialized receipt at 64 KiB.
        bounded = []
        size = 0
        for item in values:
            size += len(item.model_dump_json().encode())
            if size > 50000:
                break
            bounded.append(item.model_dump(mode="json"))
        return ToolResponse(content={"revisions": bounded}, cost_usd=0)

    async def revalidate(self, request: ToolRequest, response: ToolResponse) -> None:
        values = response.content.get("revisions")
        if not isinstance(values, list):
            raise ValueError("invalid world retrieval receipt")
        context = tuple(WorldRevision.model_validate(x) for x in values)
        await self.knowledge.revalidate(self.principal, context)
