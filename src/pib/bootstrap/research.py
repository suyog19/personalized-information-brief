"""Explicit research composition on the existing worker, with no live default."""

from pib.adapters.dapr.runtime import DaprAgentRuntimeAdapter
from pib.adapters.exa.search import SEARCH_MAX_COST_USD, ExaSearch
from pib.adapters.model.research_experiment_budget import ExperimentBudget, ExperimentTool
from pib.adapters.postgres.canonical_intents import PostgresCanonicalIntentRepository
from pib.adapters.postgres.database import Database
from pib.adapters.postgres.research import PostgresResearchRepository
from pib.adapters.postgres.runtime import PostgresRuntimeRepository
from pib.adapters.postgres.tracking import PostgresTrackingRepository
from pib.adapters.public_web.source import PublicSourceInspector
from pib.application.research import ResearchApplicationService, ResearchOperationGate
from pib.core.errors import ErrorCategory
from pib.core.types import VersionEnvelope
from pib.identity.models import AuthorizationRequest
from pib.identity.ports import AuthorizationPort
from pib.observability.ports import TelemetryPort
from pib.runtime.execution import ExecutionPort, Intake, RuntimeService, StepResult
from pib.runtime.models import ResourceLimits, ResumeRequest, StartRequest
from pib.runtime.persistence import RuntimeOperationRepository
from pib.runtime.policy import fail
from pib.runtime.records import AgentRunRecord
from pib.runtime.tool import RuntimeTool
from pib.tools.models import ToolPolicy
from pib.tools.public_research import PublicResearchTools


class ResearchExecutionBoundary:
    """Lifecycle fence around a supplied semantic execution; no research algorithm."""

    def __init__(
        self,
        execution: ExecutionPort,
        repository: PostgresResearchRepository,
        authorization: AuthorizationPort,
    ) -> None:
        self.execution, self.repository, self.authorization = execution, repository, authorization

    async def prepare_start(self, request: StartRequest) -> Intake:
        ref = request.input.get("research_run_ref")
        if not isinstance(ref, str):
            raise fail(ErrorCategory.INVALID_OPERATION, "RESEARCH_COMMAND_REQUIRED")
        await ResearchOperationGate(
            self.repository, self.authorization, request.principal, ref, request.agent_run_id
        ).check()
        persisted = await self.repository.start_command(request.principal, ref)
        if persisted != request:
            raise fail(ErrorCategory.CONCURRENCY_CONFLICT, "RESEARCH_COMMAND_MISMATCH")
        intake = await self.execution.prepare_start(request)
        if (
            intake.conversation_id != request.input["conversation_id"]
            or intake.evidence.conversation_id != intake.conversation_id
            or intake.working_state.get("research_run_ref") != ref
        ):
            raise fail(ErrorCategory.INVALID_OPERATION, "RESEARCH_LINEAGE_MISMATCH")
        return intake

    async def prepare_resume(self, record: AgentRunRecord, request: ResumeRequest) -> Intake:
        raise fail(ErrorCategory.INVALID_OPERATION, "RESEARCH_RESUME_UNSUPPORTED")

    def step_identity(self, record: AgentRunRecord) -> str:
        return self.execution.step_identity(record)

    async def step(self, record: AgentRunRecord) -> StepResult:
        # The semantic execution must retain its immutable research identity in state.
        ref = record.working_state.get("research_run_ref")
        if not isinstance(ref, str):
            raise fail(ErrorCategory.INVALID_OPERATION, "RESEARCH_COMMAND_REQUIRED")
        publication = await self.repository.get(record.principal, ref)
        if publication is not None:
            decision = await self.authorization.authorize(
                AuthorizationRequest(
                    principal=record.principal, action="pii.research.execute", resource_ref=ref
                )
            )
            if not decision.allowed:
                raise fail(ErrorCategory.AUTHORIZATION_DENIED, "RESEARCH_EXECUTION_DENIED")
            # Completed publication is a read-only replay. New calls remain fenced.
            return StepResult(
                working_state=record.working_state, result_ref=publication.briefing.briefing_ref
            )
        await ResearchOperationGate(
            self.repository, self.authorization, record.principal, ref, record.snapshot.agent_run_id
        ).check()
        return await self.execution.step(record)


def compose_research_application(
    *,
    database: Database,
    runtime: DaprAgentRuntimeAdapter,
    execution: ExecutionPort,
    authorization: AuthorizationPort,
    telemetry: TelemetryPort,
    versions: VersionEnvelope,
    limits: ResourceLimits,
) -> ResearchApplicationService:
    """Called only by an approved deployment after its live/retention gates.

    No placeholder execution is registered by ordinary local/production startup.
    The caller supplies the future prompt-first execution and approved cost policy.
    """
    repository = PostgresResearchRepository(database)
    runtime.register_execution_service(
        versions.agent_definition,
        RuntimeService(
            repository=PostgresRuntimeRepository(database, versions),
            execution=ResearchExecutionBoundary(execution, repository, authorization),
            authorization=authorization,
            telemetry=telemetry,
        ),
    )
    return ResearchApplicationService(
        repository,
        PostgresTrackingRepository(database),
        PostgresCanonicalIntentRepository(database),
        authorization,
        runtime,
        versions,
        limits,
    )


def compose_research_tools(
    *,
    api_key: str,
    record: AgentRunRecord,
    research_run_ref: str,
    repository: PostgresResearchRepository,
    operations: RuntimeOperationRepository,
    authorization: AuthorizationPort,
    telemetry: TelemetryPort,
    experiment_budget: ExperimentBudget | None = None,
) -> PublicResearchTools:
    """Only execution composition calls this, after deployment and budget approval."""
    gate = ResearchOperationGate(
        repository, authorization, record.principal, research_run_ref, record.snapshot.agent_run_id
    )
    timeout = min(20, record.limits.operation_timeout_seconds)
    return PublicResearchTools(
        RuntimeTool(
            provider=ExperimentTool(ExaSearch(api_key), experiment_budget, SEARCH_MAX_COST_USD)
            if experiment_budget is not None
            else ExaSearch(api_key),
            repository=operations,
            authorization=authorization,
            gate=gate,
            principal=record.principal,
            agent_run_id=record.snapshot.agent_run_id,
            versions=record.snapshot.versions,
            policy=ToolPolicy(max_cost_usd=SEARCH_MAX_COST_USD, timeout_seconds=timeout),
            telemetry=telemetry,
        ),
        RuntimeTool(
            provider=ExperimentTool(PublicSourceInspector(), experiment_budget, 0)
            if experiment_budget is not None
            else PublicSourceInspector(),
            repository=operations,
            authorization=authorization,
            gate=gate,
            principal=record.principal,
            agent_run_id=record.snapshot.agent_run_id,
            versions=record.snapshot.versions,
            policy=ToolPolicy(max_cost_usd=0, timeout_seconds=timeout),
            telemetry=telemetry,
        ),
    )
