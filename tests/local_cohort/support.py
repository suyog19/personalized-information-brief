"""Opt-in cohort fixtures over existing product/runtime composition; zero external I/O."""

import hashlib
import json
import os
import re
from pathlib import Path
from typing import Any

from pib.adapters.postgres.canonical_intents import PostgresCanonicalIntentRepository
from pib.adapters.postgres.research_execution import PostgresResearchSessions
from pib.adapters.postgres.runtime import PostgresRuntimeRepository
from pib.adapters.postgres.tracking import PostgresTrackingRepository
from pib.adapters.postgres.workbench import PostgresConversationHistory
from pib.agents.research.models import ResearchDecision
from pib.application.knowledge_capability import KnowledgeContextRequest
from pib.application.orchestration.service import ApplicationOrchestrator
from pib.application.research_history import ResearchHistory
from pib.application.services.research import ResearchApplicationService
from pib.bootstrap.local_runtime import compose_local_runtime
from pib.bootstrap.research_execution import ResearchExecution, research_versions
from pib.core.errors import ErrorCategory
from pib.identity.models import AuthorizationDecision, Principal
from pib.memory.learning import NarrativeProposal
from pib.runtime.execution import RuntimeService
from pib.runtime.policy import fail
from scripts.test_stack_files import append_bounded
from tests.phase7_support import Fence, Privacy
from tests.runtime.integrated_research_support import (
    ResearchModel,
    RightsTools,
    install,
)
from tests.runtime.integrated_research_support import (
    application as research_fixture,
)
from tests.runtime.support import TestAuthorization

ROOT = Path(__file__).parent
PERSONAS = json.loads((ROOT / "personas-v1.json").read_text())
WORLD = json.loads((ROOT / "source-world-v1.json").read_text())


def witness(kind: str, **fields: Any) -> None:
    append_bounded(
        Path(os.environ["PII_TEST_EVIDENCE"]) / "cohort-fixtures.jsonl",
        (json.dumps({"kind": kind, **fields}, sort_keys=True) + "\n").encode(),
        512_000,
    )


def persona_for(principal: Principal) -> dict[str, Any]:
    token = principal.user_id.rsplit(":", 1)[-1]
    return next(p for p in PERSONAS if p["token"] == token)


class Authentication:
    def __init__(self, project: str) -> None:
        self.project = project

    async def authenticate(self, token: str) -> Principal:
        if token not in {p["token"] for p in PERSONAS}:
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "TEST_COHORT_PRINCIPAL_REQUIRED")
        return Principal(user_id="runtime-test:" + self.project + ":" + token)


class Authorization(TestAuthorization):
    def __init__(self, project: str) -> None:
        self.identities = {"runtime-test:" + project + ":" + p["token"] for p in PERSONAS}

    async def authorize(self, request: Any) -> AuthorizationDecision:
        if (
            request.principal.user_id not in self.identities
            or request.principal.tenant_id is not None
        ):
            return AuthorizationDecision(
                allowed=False, policy_version="cohort-v1", reason_code="FOREIGN"
            )
        if request.action in {
            "pii.knowledge.manage",
            "pii.knowledge.retrieve",
            "pii.research.execute",
        }:
            return AuthorizationDecision(
                allowed=True, policy_version="cohort-v1", reason_code="TEST_ONLY"
            )
        return await super().authorize(request)


class Semantics:
    async def evaluate(self, principal: Principal, signal: Any) -> tuple[NarrativeProposal, ...]:
        p = persona_for(principal)
        witness("learning", persona=p["id"], mode=signal.mode)
        if signal.mode != "CORRECTION" or signal.current_narratives:
            return ()  # A declared NO_CHANGE, never a semantic-learning claim.
        assert signal.sanitized_excerpts == (p["knowledge"],)
        return (
            NarrativeProposal("profile-" + p["id"], p["knowledge"], None, fidelity_accepted=True),
        )


def selected(value: dict[str, Any]) -> dict[str, Any] | None:
    dialogue = value.get("original_dialogue", [])
    # Explicit fixture selector, not a semantic classifier or a product decision.
    for turn in reversed(dialogue):
        match = re.search(r"fixture=(PER-[A-Z0-9-]+);epoch=([12])", turn["text"])
        if match:
            return WORLD["timelines"][match[1]][int(match[2]) - 1]
    return None


class SnapshotModel(ResearchModel):
    def __init__(self, database: Any, snapshot: dict[str, Any]) -> None:
        super().__init__(database, snapshot["mode"])
        self.snapshot = snapshot

    def proposal(self, value: dict[str, Any], operation_ref: str) -> dict[str, Any]:
        output = super().proposal(value, operation_ref)
        claim = self.snapshot["claim"]
        for assessment in output["assessments"]:
            assessment.update(claim=claim, supporting_excerpt=claim)
        for finding in output["outcome"]["findings"]:
            finding["claim"] = claim
        for finding in output["briefing"]["findings"]:
            finding["text"] = claim
        return output


class Model(ResearchModel):
    async def generate(self, request: Any, output_type: Any) -> Any:
        value = json.loads(request.input_json)
        advisory = value.get("advisory_personalization")
        if advisory is not None:
            witness(
                "advisory",
                operation=request.operation_ref,
                narrative_ids=[n["id"] for n in advisory["narratives"]],
                outcome=advisory["availability"]
                if "availability" in advisory
                else advisory.get("outcome"),
            )
        snapshot = selected(value)
        if snapshot is None:
            return await super().generate(request, output_type)
        run_ref = value.get("run_ref") or value.get("proposal", {}).get("outcome", {}).get(
            "run_ref"
        )
        if run_ref:
            async with self.database.transaction() as cx:
                row = await (
                    await cx.execute(
                        "SELECT count(*) AS n FROM pii.research_runs r "
                        "JOIN pii.research_runs current ON current.run_ref=%s "
                        "AND r.owner_scope=current.owner_scope "
                        "AND r.tracking_ref=current.tracking_ref "
                        "AND r.created_at<=current.created_at",
                        (run_ref,),
                    )
                ).fetchone()
            if row["n"] > 1:
                ident = snapshot["source_url"].split("/measurement/")[1].split("/")[0]
                snapshot = WORLD["timelines"][ident][1]
            witness(
                "research_context",
                run_ref=run_ref,
                epoch=snapshot["epoch"],
                historical_count=len(value.get("historical_context", [])),
            )
        # New delegate per operation; no mutable shared timeline selector.
        response = await SnapshotModel(self.database, snapshot).generate(request, output_type)
        if output_type is ResearchDecision:
            output = dict(response.output)
            if output["action"] == "search":
                output["query"] = "cohort:" + snapshot["source_url"].split("/measurement/")[1]
            elif output["action"] == "inspect":
                output["url"] = snapshot["source_url"]
            response = response.model_copy(update={"output": output})
        return response


class Tools(RightsTools):
    async def execute(self, request: Any) -> Any:
        arg = request.arguments.get("url") or request.arguments.get("query", "")
        match = re.search(r"(PER-[A-Z0-9-]+)/([12])", str(arg))
        assert match is not None, "Only a declared cohort fixture may be inspected"
        snapshot = WORLD["timelines"][match[1]][int(match[2]) - 1]
        base = RightsTools(self.database, self.sessions, snapshot["mode"])
        response = await base.execute(request)
        content = dict(response.content)
        if request.tool_name == "research.search":
            content["candidates"] = (
                []
                if not snapshot["source_exists"]
                else [
                    {
                        "url": snapshot["source_url"],
                        "title": "Controlled cohort snapshot",
                        "source_rights_eligible": True,
                    }
                ]
            )
            if snapshot["change"] == "duplicate-origin":
                content["candidates"] *= 2
        else:
            claim = snapshot.get("source_excerpt", snapshot["claim"])
            content["observation"].update(
                source_url=snapshot["source_url"],
                excerpt=claim,
                content_sha256=hashlib.sha256(claim.encode()).hexdigest(),
            )
            content.update(
                original_url=snapshot["source_url"],
                final_url=snapshot["source_url"],
                source_lineage=[snapshot["source_url"]],
                total_characters=len(claim),
            )
            witness(
                "inspection",
                persona=match[1],
                epoch=snapshot["epoch"],
                simulated_date=snapshot["simulated_date"],
                operation=request.operation_ref,
                content_sha256=hashlib.sha256(claim.encode()).hexdigest(),
            )
        return response.model_copy(update={"content": content})


async def compose(database: Any, telemetry: Any, project: str) -> Any:
    authority, authentication = Authorization(project), Authentication(project)
    model = Model(database, "supported")
    api = compose_local_runtime(
        database=database,
        model=model,
        authentication=authentication,
        authorization=authority,
        telemetry=telemetry,
        provider_name="test",
        model_name="test",
        input_token_price_usd=0.0000004,
        output_token_price_usd=0.0000016,
        privacy=Privacy(),
        sanitizer=Privacy(),
        restore_fence=Fence(),
        semantics=Semantics(),
        dapr_host="sidecar",
        dapr_port="50001",
    )
    # Reuse the existing versioned programme fixture; seed it once before serving.
    _, _, program = research_fixture(database.dsn, "supported")
    program = program.model_copy(update={"program_ref": "synthetic-cohort-v1"})
    app = api.application
    await install(app, program)
    versions = research_versions(program)
    sessions = PostgresResearchSessions(database)
    operations = PostgresRuntimeRepository(database, versions)
    tools = Tools(database, sessions, "supported")
    execution = ResearchExecution(
        model=model,
        operations=operations,
        sessions=sessions,
        artifacts=sessions.artifacts,
        canonical=PostgresCanonicalIntentRepository(database),
        authorization=authority,
        tools=tools,
        telemetry=telemetry,
        tracking=PostgresTrackingRepository(database),
        history=PostgresConversationHistory(database),
    )
    service = RuntimeService(
        repository=operations, execution=execution, authorization=authority, telemetry=telemetry
    )
    app.runtime.register_execution_service(versions.agent_definition, service)
    research = ResearchApplicationService(
        tracking=PostgresTrackingRepository(database),
        canonical=PostgresCanonicalIntentRepository(database),
        sessions=sessions,
        orchestrator=ApplicationOrchestrator(app.runtime, versions),
        authorization=authority,
        rights=tools,
        program=program,
        versions=versions,
    )
    execution.research_history = ResearchHistory(research, sessions)
    api.product.research = research
    api.product.workbench.research = research
    # No workbench DEV-owner override. Tests use normal public reads and app ports.
    return api


async def retrieval(capability: Any, principal: Principal, task: str) -> Any:
    return await capability.retrieve(principal, KnowledgeContextRequest(task, "intent_formation"))
