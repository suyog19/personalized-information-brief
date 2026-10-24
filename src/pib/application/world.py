"""Access/rights admission for reusable context, separate from current evidence."""

import asyncio
from typing import Protocol

from pib.application.capabilities import CapabilityReader, DisabledCapabilities
from pib.core.errors import ErrorCategory, PortError
from pib.core.world import WorldQuery, WorldRevision, merge_world_context
from pib.identity.models import AuthorizationRequest, Principal
from pib.identity.ports import AuthorizationPort
from pib.persistence.world import WorldRepository
from pib.runtime.policy import fail
from pib.tools.models import ToolRequest, ToolResponse


class WorldRights(Protocol):
    async def revalidate_evidence(self, principal: Principal, run_ref: str) -> None: ...


class WorldKnowledge:
    MAX_CANDIDATES = 64
    MAX_SOURCE_CHECKS = 256

    def __init__(
        self,
        repository: WorldRepository,
        authorization: AuthorizationPort,
        rights: WorldRights,
        *,
        capabilities: CapabilityReader | None = None,
    ) -> None:
        self.repository, self.authorization, self.rights = repository, authorization, rights
        self.capabilities = capabilities or DisabledCapabilities()

    async def require_enabled(self) -> None:
        if not (await self.capabilities.current()).enable_world_knowledge:
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "WORLD_KNOWLEDGE_DISABLED")

    async def revalidate_for_use(
        self, principal: Principal, context: tuple[WorldRevision, ...]
    ) -> None:
        await self.require_enabled()
        await self.revalidate(principal, context)
        await self.require_enabled()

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
        self,
        principal: Principal,
        run_ref: str,
        query: WorldQuery,
        *,
        require_complete: bool = False,
        related_to_refs: tuple[str, ...] = (),
    ) -> tuple[WorldRevision, ...]:
        await self.require_enabled()
        query = WorldQuery.model_validate_json(query.model_dump_json())
        # One ranked snapshot, bounded overfetch plus one internal exhaustion sentinel.
        # Neither denied candidates nor candidate-window metadata leave this capability.
        async with asyncio.timeout(30):
            items = await self.repository.find(
                principal,
                query,
                candidate_limit=self.MAX_CANDIDATES + 1,
                **({"related_to_refs": related_to_refs} if related_to_refs else {}),
            )
            allowed = []
            checks = 0
            for item in items[: self.MAX_CANDIDATES]:
                checks += len(item.source_run_refs)
                if checks > self.MAX_SOURCE_CHECKS:
                    raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "WORLD_SELECTION_BOUND")
                try:
                    await self.revalidate(principal, (item,))
                except PortError as error:
                    if error.error.code in {
                        "WORLD_CONTEXT_DENIED",
                        "WORLD_CONTEXT_UNAVAILABLE",
                        "WORLD_CONTEXT_EXPIRED",
                        "WORLD_SOURCE_EXPIRED",
                        "RESEARCH_SOURCE_RIGHTS_REVOKED",
                        "RESEARCH_UNAVAILABLE",
                    }:
                        continue
                    raise
                allowed.append(item)
                if len(allowed) == query.limit + int(require_complete):
                    break
            if len(allowed) > query.limit:
                raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "WORLD_CONTINUITY_BOUND")
            if len(allowed) < query.limit and len(items) > self.MAX_CANDIDATES:
                raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "WORLD_SELECTION_BOUND")
            result = tuple(allowed)
            checks += len({ref for item in result for ref in item.source_run_refs})
            if checks > self.MAX_SOURCE_CHECKS:
                raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "WORLD_SELECTION_BOUND")
            await self.revalidate(principal, result)
            await self.require_enabled()
            await self.repository.bind(principal, run_ref, result)
            await self.require_enabled()
            return result

    async def assemble_continuity(
        self,
        principal: Principal,
        run_ref: str,
        prior_runs: tuple[str, ...],
        goal: str,
        *,
        include_relationships: bool = False,
    ) -> tuple[tuple[WorldRevision, ...], int]:
        """Select candidates, never infer semantic identity or create knowledge."""
        await self.require_enabled()
        if len(prior_runs) > 3:
            raise ValueError("continuity history exceeds bound")
        async with asyncio.timeout(60):
            epoch = await self.repository.continuity_epoch(principal)
            await self._check_runs(principal, prior_runs)
            identities = await self.repository.continuity_identities(
                principal,
                prior_runs,
                **({"include_relationships": True} if include_relationships else {}),
            )
            direct = (
                await self.retrieve(
                    principal,
                    run_ref,
                    WorldQuery(
                        identity_refs=identities,
                        kinds=() if include_relationships else ("SIGNAL", "EVENT"),
                        limit=12,
                    ),
                    require_complete=True,
                )
                if identities
                else ()
            )
            if {x.update.identity_ref for x in direct} != set(identities):
                raise fail(ErrorCategory.AUTHORIZATION_DENIED, "WORLD_CONTINUITY_UNAVAILABLE")
            # Conservative lexical discovery supplements exact historical identities.
            # Blank goals never authorize a scan of unrelated owner knowledge.
            discovered = (
                await self.retrieve(
                    principal,
                    run_ref,
                    WorldQuery(text=goal[:500], kinds=("SIGNAL",), limit=12),
                    require_complete=True,
                )
                if goal.strip()
                else ()
            )
            try:
                context = merge_world_context(direct, discovered)
                if include_relationships and context:
                    # Exact graph adjacency selects candidates, never semantic equivalence.
                    relations = await self.retrieve(
                        principal,
                        run_ref,
                        WorldQuery(kinds=("RELATIONSHIP", "EVENT"), limit=12),
                        require_complete=True,
                        related_to_refs=tuple(x.update.identity_ref for x in context),
                    )
                    context = merge_world_context(context, relations)
                    known = {(x.update.identity_ref, x.revision) for x in context}
                    needed = {
                        (link.target_ref, link.target_version)
                        for item in relations
                        for link in item.update.links
                    } - known
                    if needed:
                        endpoints = await self.retrieve(
                            principal,
                            run_ref,
                            WorldQuery(
                                identity_refs=tuple(sorted({ref for ref, _ in needed})),
                                include_history=True,
                                limit=12,
                            ),
                            require_complete=True,
                        )
                        if not needed.issubset(
                            {(x.update.identity_ref, x.revision) for x in endpoints}
                        ):
                            raise fail(
                                ErrorCategory.AUTHORIZATION_DENIED,
                                "WORLD_RELATIONSHIP_ENDPOINT_UNAVAILABLE",
                            )
                        # Preserve every consulted revision, including current and linked history.
                        context = merge_world_context(context, endpoints)

            except ValueError:
                raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "WORLD_CONTINUITY_BOUND") from None
            if epoch != await self.repository.continuity_epoch(principal):
                raise fail(ErrorCategory.CONCURRENCY_CONFLICT, "WORLD_CONTINUITY_CHANGED")
            await self.require_enabled()
            return context, epoch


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
        try:
            values = merge_world_context((), values)
        except ValueError:
            raise fail(
                ErrorCategory.RESOURCE_LIMIT_REACHED, "WORLD_CONTEXT_BOUND_OR_CHANGED"
            ) from None
        return ToolResponse(
            content={"revisions": [x.model_dump(mode="json") for x in values]}, cost_usd=0
        )

    async def revalidate(self, request: ToolRequest, response: ToolResponse) -> None:
        values = response.content.get("revisions")
        if not isinstance(values, list):
            raise ValueError("invalid world retrieval receipt")
        context = tuple(WorldRevision.model_validate(x) for x in values)
        await self.knowledge.revalidate_for_use(self.principal, context)
