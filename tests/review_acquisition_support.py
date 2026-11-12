"""Unpaid controlled source/model fixtures; real application and accounting wiring."""

import hashlib
import json
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import httpx
from pydantic import ValidationError

from pib.adapters.research_tools.http import (
    ExaSearchAdapter,
    PublicSourceInspector,
    ResearchToolProvider,
)
from pib.agents.research.models import ResearchDecision
from pib.application.research_capabilities import research_capability_snapshot
from pib.bootstrap.research import AuthorizedResearchTools
from pib.core.research_review import ResearchReviewResponse
from pib.model.capacity import OutputCapacityPolicy
from pib.model.models import ModelResponse, ModelUsage
from pib.runtime.policy import fingerprint
from pib.tools.models import ToolResponse
from pib.tools.research import SearchResult
from tests.runtime.integrated_research_support import (
    ResearchModel,
    RightsTools,
    application,
    count_call,
)
from tests.unit.test_research_configuration import configuration
from tests.unit.test_research_source_tools import public_dns

FIRST = "https://source.example/measurement"
SECOND = "https://other-source.example/measurement"


class AcquisitionModel(ResearchModel):
    scenario = "accept"
    qualified_gap = False

    async def generate(self, request, output_type):
        value = json.loads(request.input_json)
        if issubclass(output_type, ResearchDecision):
            gap = value.get("gap_recovery")
            if gap:
                refs = [
                    r["requirement_ref"] for r in gap["requirements"] if r.get("requirement_ref")
                ]
                output = {
                    "action": "inspect",
                    "skill": "inspection",
                    "summary": "Inspect retained comparison candidate",
                    "url": SECOND,
                    "requirement_refs": refs,
                }
                if len(value["observations"]) > 1 or self.scenario == "stop":
                    output = {
                        "action": "finish",
                        "skill": "synthesis",
                        "summary": "Bounded investigation complete",
                    }
                elif self.scenario == "reviewer-only":
                    output["url"] = "https://reviewer-only.example/measurement"
                elif self.scenario == "stale":
                    output["requirement_refs"] = ["gap:stale:0"]
                elif (
                    self.scenario == "parallel"
                    and sum(h["action"] == "search" for h in value["history"]) == 1
                ):
                    output = {
                        "action": "search_parallel",
                        "skill": "discovery",
                        "summary": "Inspect two independent metadata leads",
                        "requirement_refs": refs,
                        "discovery_choices": [
                            {"query": query, "discovery_capability_ref": "exa.metadata.v0.1"}
                            for query in (
                                "Comparison measurement original",
                                "Comparison measurement source",
                            )
                        ],
                    }
            elif not value["history"]:
                output = {
                    "action": "search",
                    "skill": "discovery",
                    "query": "Controlled measurements",
                    "summary": "Find candidate original sources",
                }
            elif not value["observations"]:
                output = {
                    "action": "inspect",
                    "skill": "inspection",
                    "url": FIRST,
                    "summary": "Read initial measurement",
                }
            else:
                output = {
                    "action": "finish",
                    "skill": "synthesis",
                    "summary": "Submit initial findings",
                }
            await count_call(self.database, "decision", request.operation_ref, value["run_ref"])
            response = ModelResponse(
                output=output_type.model_validate(output).model_dump(mode="json"),
                provider="test",
                model="test",
                usage=ModelUsage(),
            )
        else:
            response = await super().generate(request, output_type)
            if issubclass(output_type, ResearchReviewResponse):
                output = response.output
                observed = value["observations"]
                if self.scenario == "retained":
                    corrected = bool(value.get("correction_feedback"))
                    output["verdict"] = "ACCEPT" if corrected else "REJECT"
                    output["issues"] = (
                        []
                        if corrected
                        else [
                            {
                                "severity": "MATERIAL",
                                "category": "missing_recognition",
                                "summary": "Retain the disclosed measurement qualification.",
                                "finding_refs": [
                                    value["proposal"]["outcome"]["findings"][0]["finding_ref"]
                                ],
                                "observation_refs": [observed[0]["observation_ref"]],
                            }
                        ]
                    )
                    output["sufficiency"]["stopping"] = "JUSTIFIED" if corrected else "PREMATURE"
                    return response.model_copy(
                        update={
                            "output": output_type.model_validate(output).model_dump(mode="json"),
                            "usage": ModelUsage(input_tokens=100, output_tokens=100),
                        }
                    )
                missing = len(observed) < 2 or self.scenario in {"reject", "unhelpful"}
                audit = output["sufficiency"]
                audit["requirements"].append(
                    {
                        "requirement": "The independent comparison measurement.",
                        "status": "UNANSWERED" if missing else "ESTABLISHED",
                        "material": True,
                        "reported_faithfully": True,
                        "observation_refs": [] if missing else [observed[1]["observation_ref"]],
                        "explanation": "Controlled comparison; no semantic quality claim.",
                    }
                )
                if missing:
                    output["verdict"] = "REJECT"
                    output["issues"] = [
                        {
                            "severity": "MATERIAL",
                            "category": "coverage",
                            "summary": "The material comparison is missing.",
                        }
                    ]
                    audit["stopping"] = "PREMATURE"
                    if self.qualified_gap and len(observed) < 2:
                        output["verdict"] = "QUALIFY"
                        output["issues"] = []
                        audit["stopping"] = "LIMITED"
                elif self.scenario == "qualify":
                    output["verdict"] = "QUALIFY"
                response = response.model_copy(
                    update={"output": output_type.model_validate(output).model_dump(mode="json")}
                )
        return response.model_copy(
            update={"usage": ModelUsage(input_tokens=100, output_tokens=100)}
        )

    def proposal(self, value, operation_ref):
        value = {
            **value,
            "observations": sorted(value["observations"], key=lambda o: o["source_url"] != FIRST),
        }
        output = super().proposal(value, operation_ref)
        if self.scenario == "qualify" or (self.qualified_gap and len(value["observations"]) < 2):
            output["outcome"].update(
                assessment="PARTIAL",
                stop_reason="EVIDENCE_INSUFFICIENT",
                limitations=["Controlled measurements do not establish broader applicability."],
            )
            output["briefing"]["limitations"] = output["outcome"]["limitations"]
        if len(value["observations"]) > 1 and self.scenario != "unhelpful":
            suffix = hashlib.sha256((operation_ref + ":comparison").encode()).hexdigest()
            source = value["observations"][1]
            claim = "Another measurement is 9."
            assert claim in source["excerpt"], source
            output["assessments"].append(
                {
                    "assessment_ref": "assessment:" + suffix,
                    "observation_ref": source["observation_ref"],
                    "claim": claim,
                    "supporting_excerpt": claim,
                    "support": "SUPPORTED",
                }
            )
            output["outcome"]["findings"].append(
                {
                    "finding_ref": "finding:" + suffix,
                    "claim": claim,
                    "assessment_refs": ["assessment:" + suffix],
                }
            )
            output["briefing"]["findings"].append(
                {
                    "finding_ref": "finding:" + suffix,
                    "text": claim,
                    "citation_observation_refs": [source["observation_ref"]],
                }
            )
        return output


class AcquisitionTools(RightsTools):
    """Synthetic discovery only; actual inspector/permissions over an HTTP fixture."""

    def __init__(self, database, sessions, authorized, scenario):
        super().__init__(database, sessions, "supported")
        self.authorized, self.scenario = authorized, scenario

    async def inspection_available(self, url):
        return await self.authorized.inspection_available(url)

    async def source_access(self, settings):
        return await self.authorized.source_access(settings)

    async def revalidate(self, request, response):
        if request.tool_name == "research.inspect":
            await self.authorized.revalidate(request, response)

    async def revalidate_evidence(self, principal, run_ref):
        await self.authorized.revalidate_evidence(principal, run_ref)

    async def revalidate_brief(self, brief):
        await self.authorized.revalidate_brief(brief)

    async def execute(self, request):
        await count_call(self.database, request.tool_name, request.operation_ref, "tool")
        if request.tool_name == "research.inspect":
            return await self.authorized.provider.execute(request)
        result = SearchResult(
            status="OK",
            reason="Controlled independently retained metadata, not evidence",
            candidates=tuple(
                {"url": u, "title": "Measurement", "source_rights_eligible": True}
                for u in (() if self.scenario == "no-lead" else (FIRST, SECOND))
            ),
            rights_ref="synthetic-discovery",
            retention_until=datetime.now(UTC) + timedelta(hours=2),
        )
        return ToolResponse(content=result.model_dump(mode="json"), cost_usd=0.007)


def acquisition_application(
    dsn,
    path,
    scenario="accept",
    *,
    retained_program=None,
    tool_allocation=None,
    qualified_gap=False,
    composition=False,
):
    composition = composition or scenario == "composition"
    if retained_program is not None:
        tool_allocation = retained_program.tool_allocation

    class Model(AcquisitionModel):
        pass

    Model.scenario = scenario
    Model.qualified_gap = qualified_gap
    app, research, program = application(
        dsn,
        "brief-supported" if composition else "supported",
        model_factory=Model,
        tool_allocation=tool_allocation,
    )
    program = program.model_copy(
        update={
            "program_ref": "acquisition-test:" + uuid4().hex,
            "source_policy_ref": fingerprint([]),
            "limits": program.limits.model_copy(
                update={
                    "max_total_tokens": 500000,
                    "max_model_calls": 24,
                    "max_steps": 16,
                    "max_tool_calls": (
                        tool_allocation.initial_tool_calls + tool_allocation.recovery_tool_calls
                    )
                    if tool_allocation is not None
                    else (3 if scenario == "composition" else 12),
                    "output_capacity_policy": None
                    if scenario == "unknown"
                    else OutputCapacityPolicy(),
                }
            ),
        }
    )
    if retained_program is not None:
        program = retained_program
    calls, grants = [], []
    if composition:
        from tests.unit.test_research_source_tools import source_grant

        grants.extend(
            source_grant(host).model_copy(
                update={
                    "rights_ref": "controlled-source:" + host,
                    "expires_at": datetime.now(UTC) + timedelta(hours=2),
                    "retention_until": datetime.now(UTC) + timedelta(hours=2),
                }
            )
            for host in ("source.example", "other-source.example")
        )
        program = program.model_copy(
            update={"source_policy_ref": fingerprint([g.model_dump(mode="json") for g in grants])}
        )
    research.program = program
    base = configuration()
    config = base.model_copy(
        update={
            "source_rights": tuple(grants),
            "program": program,
            "discovery_rights": base.discovery_rights.model_copy(
                update={"rights_ref": program.provider_rights_ref}
            ),
        }
    )
    path.write_text(config.model_dump_json())

    def page(request):
        calls.append("https://" + request.headers["host"] + request.url.path)
        if request.url.path == "/robots.txt":
            return httpx.Response(404)
        if request.headers["host"] == "other-source.example" and scenario == "source-fails":
            return httpx.Response(503)
        return httpx.Response(
            200,
            headers={"content-type": "text/plain"},
            text=(
                "No comparison measurement is reported."
                if scenario == "unhelpful"
                else "Another measurement is 9."
            )
            if request.headers["host"] == "other-source.example"
            else "Measured result 42.",
        )

    provider = ResearchToolProvider(
        ExaSearchAdapter(None, lambda: None),
        PublicSourceInspector(
            lambda: tuple(grants),
            capabilities=research.capabilities,
            retention_until=lambda: datetime.now(UTC) + timedelta(hours=2),
            resolver=public_dns,
            transport=httpx.MockTransport(page),
        ),
    )
    authorized = AuthorizedResearchTools(provider, research.sessions, path, config)
    service = app.runtime.execution_services[research.versions.agent_definition]
    service.fixture_failures = []
    execute = service.execution._step

    async def observed_step(record):
        try:
            return await execute(record)
        except (ValueError, TypeError, KeyError) as error:
            service.fixture_failures.append(
                str([{"loc": e["loc"], "msg": e["msg"]} for e in error.errors()])
                if isinstance(error, ValidationError)
                else str(error)
            )
            raise

    service.execution._step = observed_step
    research.sessions.source_storage_check = authorized.check_stored_source
    service.repository.source_check = authorized.check_stored_source
    tools = AcquisitionTools(app.database, research.sessions, authorized, scenario)
    service.execution.tools = tools
    research.tools = tools
    snapshot = research_capability_snapshot(
        inspection_feedback=False, html_selection=False, pdf_inspection=False
    )
    snapshot["versions"].update(
        {
            "research-review-remedy": "v0.1",
            "research-sequence-feasibility": "v0.1",
            "research-review-acquisition": "v0.1",
        }
    )
    if qualified_gap:
        snapshot["versions"]["research-evidence-gap-recovery"] = "v0.3"
        snapshot["versions"]["research-locator-judgment"] = "v0.1"
    research.research_capabilities = snapshot
    research.orchestrator.runtime = service
    return app, research, program, service, calls, grants


def main():
    import asyncio
    import os
    import time
    from pathlib import Path

    from pib.bootstrap.research import ResearchConfiguration

    path = Path(os.environ["PIB_TEST_ACQUISITION_CONFIG"])
    program = ResearchConfiguration.model_validate_json(path.read_bytes()).program
    app, *_ = acquisition_application(
        os.environ["PIB_TEST_POSTGRES_DSN"],
        path,
        retained_program=program,
        qualified_gap=os.environ.get("PIB_TEST_ACQUISITION_QUALIFIED") == "1",
    )
    app.runtime.start_worker()
    Path(os.environ["PIB_TEST_WORKER_READY"]).write_text("ready")
    while True:
        with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
            runner.run(app.runtime.reconcile())
        time.sleep(0.2)


if __name__ == "__main__":
    main()
