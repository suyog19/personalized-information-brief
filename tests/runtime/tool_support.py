"""Single fake tool step for real process-crash tests; no semantic research loop."""

from types import SimpleNamespace

from pib.adapters.dapr.runtime import DaprAgentRuntimeAdapter
from pib.adapters.postgres.database import Database
from pib.adapters.postgres.runtime import PostgresRuntimeRepository
from pib.adapters.postgres.telemetry import PostgresTelemetry
from pib.bootstrap.durable_runtime import deployed_versions
from pib.core.errors import ErrorCategory
from pib.identity.models import AuthorizationDecision
from pib.persistence.models import ConversationEvidence
from pib.runtime.execution import Intake, RuntimeService, StepResult
from pib.runtime.policy import fail
from pib.runtime.tool import RuntimeTool, tool_operation_ref
from pib.tools.models import ToolPolicy, ToolRequest, ToolResponse


class Policy:
    async def authorize(self, request):
        return AuthorizationDecision(
            allowed=request.principal.user_id.startswith("runtime-test:")
            and request.principal.tenant_id is None,
            policy_version="synthetic-tool-policy",
            reason_code="SYNTHETIC",
        )


class Gate:
    async def check(self):
        pass  # Synthetic generic tool plumbing only, not research resource authorization.


class Provider:
    def __init__(self, database):
        self.database = database

    async def execute(self, request):
        async with self.database.transaction() as cx:
            await cx.execute(
                "CREATE TABLE IF NOT EXISTS pii.test_tool_calls (operation_ref text NOT NULL)"
            )
            await cx.execute("INSERT INTO pii.test_tool_calls VALUES(%s)", (request.operation_ref,))
        return ToolResponse(content={"synthetic": "result"}, cost_usd=0.01)


class Execution:
    def __init__(self, database, repository, authorization, telemetry):
        self.database, self.repository = database, repository
        self.authorization, self.telemetry = authorization, telemetry

    async def prepare_start(self, request):
        conversation = request.input["conversation_id"]
        return Intake(
            conversation_id=conversation,
            evidence=ConversationEvidence(
                evidence_ref="tool-test:" + request.agent_run_id,
                conversation_id=conversation,
                role="user",
                original_expression="Synthetic plumbing only",
            ),
            working_state={},
        )

    async def prepare_resume(self, record, request):
        raise fail(ErrorCategory.INVALID_OPERATION, "SYNTHETIC_NO_HUMAN_WAIT")

    def step_identity(self, record):
        return record.snapshot.agent_run_id + ":synthetic-tool-step"

    async def step(self, record):
        tool = RuntimeTool(
            provider=Provider(self.database),
            repository=self.repository,
            authorization=self.authorization,
            gate=Gate(),
            principal=record.principal,
            agent_run_id=record.snapshot.agent_run_id,
            versions=record.snapshot.versions,
            policy=ToolPolicy(max_cost_usd=0.02, timeout_seconds=2),
            telemetry=self.telemetry,
        )
        await tool.execute(
            ToolRequest(
                operation_ref=tool_operation_ref(self.step_identity(record), "action:1"),
                tool_name="synthetic-search",
                tool_version="v1",
                arguments={"query": "synthetic"},
            )
        )
        return StepResult(working_state={}, result_ref="synthetic-tool-result")


def application(dsn, *, telemetry=None):
    database = Database(dsn)
    repository = PostgresRuntimeRepository(database, deployed_versions("test", "test"))
    authorization, telemetry = Policy(), telemetry or PostgresTelemetry(dsn)
    service = RuntimeService(
        repository=repository,
        execution=Execution(database, repository, authorization, telemetry),
        authorization=authorization,
        telemetry=telemetry,
    )
    runtime = DaprAgentRuntimeAdapter(service=service, deliveries=repository)
    return SimpleNamespace(
        runtime=runtime, service=service, repository=repository, database=database
    )
