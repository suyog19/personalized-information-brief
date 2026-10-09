"""Research resource authorization at a tool boundary; no reasoning or provider selection."""

from pib.core.errors import ErrorCategory
from pib.identity.models import AuthorizationRequest, Principal
from pib.identity.ports import AuthorizationPort
from pib.persistence.research import ResearchRepository
from pib.runtime.policy import fail


class ResearchOperationGate:
    def __init__(
        self,
        repository: ResearchRepository,
        authorization: AuthorizationPort,
        principal: Principal,
        run_ref: str,
        runtime_run_ref: str,
    ) -> None:
        self.repository, self.authorization = repository, authorization
        self.principal, self.run_ref, self.runtime_run_ref = principal, run_ref, runtime_run_ref

    async def check(self) -> None:
        decision = await self.authorization.authorize(
            AuthorizationRequest(
                principal=self.principal,
                action="pii.research.execute",
                resource_ref=self.run_ref,
            )
        )
        if not decision.allowed:
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "RESEARCH_EXECUTION_DENIED")
        await self.repository.require_live(self.principal, self.run_ref, self.runtime_run_ref)
