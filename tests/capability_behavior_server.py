"""Isolated capability browser fixture: real product/Runtime/PG, synthetic inputs.

The local driver calls RuntimeService directly instead of Dapr. HTTP acquisition
uses MockTransport and controlled DNS. No external provider or identity is used.
"""

import asyncio
import json
import os
import tempfile
from datetime import UTC, datetime, timedelta
from pathlib import Path

import httpx
import uvicorn

from pib.adapters.postgres.attention import PostgresAttentionRepository
from pib.adapters.postgres.canonical_intents import PostgresCanonicalIntentRepository
from pib.adapters.postgres.capabilities import PostgresCapabilities
from pib.adapters.postgres.final_briefs import PostgresFinalBriefs
from pib.adapters.postgres.fulfilment import PostgresMonitoring
from pib.adapters.postgres.research_content import PostgresResearchRuntimeRepository
from pib.adapters.postgres.research_execution import PostgresResearchSessions
from pib.adapters.postgres.workbench import PostgresConversationHistory
from pib.adapters.postgres.world import PostgresWorldRepository
from pib.adapters.research_tools.http import (
    ExaSearchAdapter,
    PublicSourceInspector,
    ResearchToolProvider,
)
from pib.adapters.secrets.memory import MemorySecretStore
from pib.agents.research.models import ResearchDecision
from pib.application.attention import AttentionIntelligence
from pib.application.fulfilment import FulfilmentService
from pib.application.orchestration.service import ApplicationOrchestrator
from pib.application.research_capabilities import research_capability_snapshot
from pib.application.research_history import ResearchHistory
from pib.application.services.briefs import BriefApplicationService
from pib.application.services.research import ResearchApplicationService
from pib.application.world import WorldKnowledge
from pib.bootstrap.research import AuthorizedResearchTools, ResearchConfiguration
from pib.bootstrap.research_execution import ResearchExecution, research_versions
from pib.bootstrap.runtime_server import product_api
from pib.core.research_review import ResearchReviewResponse
from pib.model.models import ModelResponse, ModelUsage
from pib.persistence.models import ConversationEvidence
from pib.runtime.execution import RuntimeService
from pib.runtime.policy import fingerprint
from tests.integration.test_research_storage import setup
from tests.provider_admin_server import Surface, SyntheticAuthentication
from tests.runtime.integrated_research_support import ResearchModel, application, install
from tests.unit.test_canonicalization import request_data
from tests.unit.test_research_source_tools import public_dns

SOURCE = (
    "The controlled instrument registered a reading of forty two units during this "
    "synthetic observation. Original prose stays private for independent evaluation."
)
CLAIM = "The reported measurement was 42 units."


class Authentication(SyntheticAuthentication):
    async def authenticate(self, token):
        principal = await super().authenticate(token)
        return principal.model_copy(update={"user_id": "runtime-test:" + principal.user_id})


class Model(ResearchModel):
    async def generate(self, request, output_type):
        if issubclass(output_type, ResearchDecision):
            value = json.loads(request.input_json)
            return ModelResponse(
                output={
                    "action": "finish" if value["history"] else "inspect",
                    "skill": "synthesis" if value["history"] else "inspection",
                    "summary": "Controlled browser investigation",
                    **({} if value["history"] else {"url": "https://source.example/measurement"}),
                },
                provider="test",
                model="test",
                usage=ModelUsage(input_tokens=10, output_tokens=10, cost_usd=0.0001),
            )
        if issubclass(output_type, ResearchReviewResponse):
            value = json.loads(request.input_json)
            if not value["observations"]:
                return await ResearchModel(self.database, "inconclusive").generate(
                    request, output_type
                )
        return await super().generate(request, output_type)

    def proposal(self, value, operation_ref):
        if not value["observations"]:
            return ResearchModel(self.database, "inconclusive").proposal(value, operation_ref)
        original_mode = self.brief_mode
        if value.get("world_knowledge_available"):
            self.brief_mode = "world"
        try:
            result = super().proposal(value, operation_ref)
        finally:
            self.brief_mode = original_mode
        for update in (result.get("world_knowledge") or {}).get("updates", []):
            update["revalidate_after"] = (datetime.now(UTC) + timedelta(days=1)).isoformat()
        for finding in result["outcome"]["findings"]:
            finding["claim"] = CLAIM
        for finding in result["briefing"]["findings"]:
            finding["text"] = CLAIM
        for assessment in result["assessments"]:
            assessment["claim"] = CLAIM
            assessment["supporting_excerpt"] = "a reading of forty two units"
        result["briefing"]["summary"] = CLAIM
        return result


class LocalDriver:
    """TEST dispatch only; production lifecycle and repository stay unchanged."""

    def __init__(self, service):
        self.service = service

    async def start(self, request):
        await self.service.start(request)
        for _ in range(16):
            outcome = await self.service.advance(request.agent_run_id)
            if outcome["status"] in {"COMPLETED", "FAILED", "CANCELLED", "WAITING_FOR_USER"}:
                break
        return (await self.service.repository.get(request.principal, request.agent_run_id)).snapshot

    async def status(self, request):
        return await self.service.status(request)

    async def cancel(self, request):
        return await self.service.cancel(request)


class ProductSurface(Surface):
    async def __call__(self, scope, receive, send):
        if scope["path"] == "/api/v1/tracking":
            return await self.api(scope, receive, send)
        return await super().__call__(scope, receive, send)


async def main():
    dsn = os.environ["PIB_TEST_POSTGRES_DSN"]
    if "tests" not in dsn:
        raise ValueError("Disposable TEST database required")
    # Prevent trusted-owner configuration/credentials from joining this fixture.
    os.environ.pop("PIB_RESEARCH_CONFIGURATION", None)
    os.environ["PIB_SECRET_BACKEND"] = "environment"
    auth = Authentication()
    owner = await auth.authenticate("synthetic-admin")
    payload = request_data()["proposal"]["semantic_payload"]
    payload.pop("revision")
    payload["lifecycle"] = "RECURRING"
    payload["lifecycle_basis"]["text"] = "Monitor the synthetic measurement hourly in UTC."
    values = await setup(principal=owner, semantic_payload=payload)
    db, _, tracking, _, record, *_ = values
    app, _, original = application(dsn, "brief-supported")
    model = Model(db, "brief-supported")
    program = original.model_copy(
        update={
            "program_ref": "browser-capabilities:" + record.id,
            "source_policy_ref": fingerprint([]),
            "brief_composition_approval_ref": None,
            "recurring_approval_ref": None,
            "expires_at": datetime.now(UTC) + timedelta(hours=3),
        }
    )
    await install(app, program)
    # Persist the original user expression for the production history reader.
    await app.repository.create(
        record.start,
        str(record.start.input["conversation_id"]),
        ConversationEvidence(
            evidence_ref="browser-expression:" + record.id,
            conversation_id=str(record.start.input["conversation_id"]),
            original_expression="Understand the synthetic measurement.",
            role="user",
        ),
        {},
    )
    settings = PostgresCapabilities(db)
    sessions = PostgresResearchSessions(db)
    canonical = PostgresCanonicalIntentRepository(db)
    calls = []

    def transport(request):
        calls.append(str(request.url))
        return (
            httpx.Response(404)
            if request.url.path == "/robots.txt"
            else httpx.Response(
                200,
                text=SOURCE,
                headers={"content-type": "text/plain"},
            )
        )

    inspector = PublicSourceInspector(
        lambda: (),
        capabilities=settings,
        retention_until=lambda: program.expires_at,
        resolver=public_dns,
        transport=httpx.MockTransport(transport),
    )
    provider = ResearchToolProvider(ExaSearchAdapter(None, lambda: None), inspector)
    with tempfile.TemporaryDirectory(prefix="pib-epic117-browser-") as directory:
        config = ResearchConfiguration(program=program, discovery_mode="DISABLED")
        path = Path(directory) / "research.json"
        path.write_text(config.model_dump_json(), encoding="utf-8")
        tools = AuthorizedResearchTools(provider, sessions, path, config)
        sessions.source_storage_check = tools.check_stored_source
        versions = research_versions(program)
        operations = PostgresResearchRuntimeRepository(db, versions)
        operations.source_check = tools.check_stored_source
        execution = ResearchExecution(
            model=model,
            operations=operations,
            sessions=sessions,
            artifacts=sessions.artifacts,
            canonical=canonical,
            authorization=app.service.authorization,
            tools=tools,
            telemetry=app.telemetry,
            tracking=tracking,
            history=PostgresConversationHistory(db),
            capabilities=settings,
        )
        runtime = RuntimeService(
            repository=operations,
            execution=execution,
            authorization=app.service.authorization,
            telemetry=app.telemetry,
        )
        briefs = PostgresFinalBriefs(db)
        research = ResearchApplicationService(
            tracking=tracking,
            canonical=canonical,
            sessions=sessions,
            orchestrator=ApplicationOrchestrator(LocalDriver(runtime), versions),
            authorization=app.service.authorization,
            rights=tools,
            program=program,
            versions=versions,
            capabilities=settings,
            research_capabilities=research_capability_snapshot(),
            final_briefs=briefs,
            briefs=BriefApplicationService(tracking, briefs, app.service.authorization, tools),
        )
        api = product_api(app, auth)
        execution.research_history = ResearchHistory(research, sessions)
        execution.world_knowledge = research.world_knowledge = WorldKnowledge(
            PostgresWorldRepository(db), app.service.authorization, tools, capabilities=settings
        )
        execution.attention = research.attention = AttentionIntelligence(
            PostgresAttentionRepository(db), app.service.authorization, tools, capabilities=settings
        )
        research.briefs.world_knowledge = research.world_knowledge
        research.briefs.attention = research.attention
        api.research = api.workbench.research = research
        api.monitoring = FulfilmentService(
            PostgresMonitoring(db),
            tracking,
            canonical,
            app.service.authorization,
            research,
            capabilities=settings,
        )
        api.workbench.monitoring = api.monitoring
        api.credentials.store = MemorySecretStore()

        async def presentations():
            while True:
                await api.service.reconcile_presentations()
                await asyncio.sleep(0.2)

        presentation_task = asyncio.create_task(presentations())

        async def monitoring():
            while True:
                await api.monitoring.sweep()
                await asyncio.sleep(0.5)

        monitoring_task = asyncio.create_task(monitoring())
        print(
            "TEST fixture: synthetic IAM/model, controlled HTTP, local Runtime driver; USD0",
            flush=True,
        )
        print("TRACKING " + record.id, flush=True)
        await uvicorn.Server(
            uvicorn.Config(
                ProductSurface(api),
                host="127.0.0.1",
                port=18158,
                access_log=False,
                loop="none",
                lifespan="off",
            )
        ).serve()
        presentation_task.cancel()
        monitoring_task.cancel()


if __name__ == "__main__":
    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
        runner.run(main())
