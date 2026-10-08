"""Opt-in daily/evidence-triggered opportunity, using the existing Runtime worker."""

from datetime import timedelta

from pib.adapters.postgres.database import owner_scope
from pib.adapters.postgres.reflection import PostgresReflection
from pib.application.knowledge_capability import RestoreFence
from pib.core.errors import ErrorCategory, PortError
from pib.core.types import VersionEnvelope
from pib.identity.models import AuthorizationRequest, Principal
from pib.identity.ports import AuthorizationPort
from pib.runtime.models import ResourceLimits
from pib.runtime.policy import fail
from pib.runtime.ports import AgentRuntimePort


class ReflectionDispatcher:
    def __init__(
        self,
        repository: PostgresReflection,
        runtime: AgentRuntimePort,
        versions: VersionEnvelope,
        authorization: AuthorizationPort,
        restore_fence: RestoreFence,
        *,
        interval: timedelta = timedelta(days=1),
        max_evidence: int = 20,
        max_excerpt_bytes: int = 32000,
    ) -> None:
        self.repository, self.runtime, self.versions = repository, runtime, versions
        self.authorization, self.restore_fence = authorization, restore_fence
        self.interval, self.max_evidence, self.max_excerpt_bytes = (
            interval,
            max_evidence,
            max_excerpt_bytes,
        )
        self.owner_cursor = ""

    async def sweep(self) -> dict[str, int]:
        """Bounded opportunity for an existing host reconciliation callback.

        No timer/service is created here. Reservations survive host restarts;
        resetting this owner-page cursor can only repeat cheap admission checks.
        """
        async with self.repository.database.transaction() as cx:
            rows = await (
                await cx.execute(
                    "SELECT g.owner_scope,g.principal FROM pii.user_knowledge_generations g "
                    "JOIN pii.user_knowledge_controls c USING(tenant_scope,owner_scope) "
                    "WHERE c.learning_enabled AND g.principal IS NOT NULL AND g.owner_scope>%s "
                    "ORDER BY g.owner_scope LIMIT 100",
                    (self.owner_cursor,),
                )
            ).fetchall()
        if not rows:
            self.owner_cursor = ""
        outcomes: dict[str, int] = {}
        for row in rows:
            self.owner_cursor = row["owner_scope"]
            try:
                principal = Principal.model_validate(row["principal"])
                if owner_scope(principal) != row["owner_scope"]:
                    raise ValueError("Owner attribution invalid")
                outcome = await self.opportunity(principal)
            except (PortError, ValueError):
                outcome = "PENDING"
            outcomes[outcome] = outcomes.get(outcome, 0) + 1
        return outcomes

    async def opportunity(
        self,
        principal: Principal,
        *,
        evidence_triggered: bool = False,
        limits: ResourceLimits | None = None,
    ) -> str:
        if not await self.restore_fence.verify():
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "RESTORE_RECONCILIATION_REQUIRED")
        allowed = await self.authorization.authorize(
            AuthorizationRequest(
                principal=principal, action="pii.knowledge.learn", resource_ref="knowledge:owner"
            )
        )
        if not allowed.allowed:
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "LEARNING_AUTHORIZATION_DENIED")
        outcome, request = await self.repository.reserve(
            principal,
            self.versions,
            limits or ResourceLimits(max_model_calls=1, max_output_tokens=2500, max_cost_usd=0.02),
            early=evidence_triggered,
            interval=self.interval,
            max_evidence=self.max_evidence,
            max_excerpt_bytes=self.max_excerpt_bytes,
        )
        if request is not None:
            await self.runtime.start(request)
            return "DISPATCHED"
        return outcome
