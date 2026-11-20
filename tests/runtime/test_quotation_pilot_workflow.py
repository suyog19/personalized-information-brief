"""Fresh, unpaid Dapr-to-brief journeys for the selected quotation profile."""

import asyncio
import hashlib
import json
import traceback
from uuid import uuid4

import httpx
import pytest

from pib.adapters.postgres.capabilities import PostgresCapabilities
from pib.adapters.postgres.final_briefs import PostgresFinalBriefs
from pib.application.research_capabilities import research_capability_snapshot
from pib.application.services.research import ResearchApplicationService
from pib.bootstrap.runtime_server import RuntimeAPI, product_api
from pib.core.brief_quotation import QUOTATION_DELIVERY_CAPABILITY, QUOTATION_DELIVERY_VERSION
from pib.core.final_brief import (
    FidelityResponse,
    QuotedFidelityResponse,
    QuotedRenderingResponse,
    RenderingResponse,
)
from pib.core.research_review import ResearchReviewResponse, SufficiencyResearchReviewResponse
from pib.identity.models import Principal
from pib.model.models import ModelResponse, ModelUsage
from pib.tools.research import InspectionResult, SourceOperationPermission
from tests.capability_support import set_capabilities
from tests.runtime.integrated_research_support import (
    ResearchModel,
    RightsTools,
    application,
    install,
    main,
)
from tests.runtime.launch_diagnostics import observe_launch
from tests.runtime.test_integrated_research_workflow import DSN, Authentication, run
from tests.runtime.test_integrated_research_workflow import pytestmark as pytestmark
from tests.runtime.test_integrated_research_workflow import research_worker as research_worker

PROSE = "Review a change before accepting it. After accepting it, check the result for errors."
SOURCE_CODE = "def twice(number):\n    return number * 2"
ILLUSTRATION = "PIB-created illustration:\nprint(2 * 7)"
GAP = "The exact source code example could not be released."
AUTHOR = "Mira Example"
TITLE = "A synthetic review guide"
URL = "https://source.example/measurement"
CODE_CASES = {"granted-code", "partial"}
WORKING_CASES = {"working-examples", "working-examples-with-grant"}
DISPLAY_CASES = {"granted-code", "working-examples-with-grant"}
WORKING_EXAMPLES = (
    "PIB-created illustration 1: Check a draft formula, accept it, then verify the result. "
    "PIB-created illustration 2: Review a proposed edit, accept it, then check the final text."
)


def requested_text(case):
    if case in WORKING_CASES:
        return "Explain the guide's advice and give two simple examples."
    return (
        "Show the exact source code example."
        if case in CODE_CASES
        else "For my private research, quote the timing of the source's two review steps."
    )


class QuotationTools(RightsTools):
    def __init__(self, database, sessions, case):
        mode = "brief-attention" if case in DISPLAY_CASES else "brief-attention-rights"
        super().__init__(database, sessions, mode)
        self.case = case

    async def quotation_exception_refs(self, permits):
        # The fixture replaces source access. The application still validates the
        # exact excerpt, independent judgment, immutable admission and release.
        return frozenset(p.observation_ref for p in permits if not p.display_excerpt)

    def validate_retained_source(self, permit):
        assert permit.source_lineage == (URL,)
        assert permit.display_excerpt == (self.case in DISPLAY_CASES)

    async def execute(self, request):
        try:
            return await self.execute_fixture(request)
        except Exception:
            traceback.print_exc()
            raise

    async def execute_fixture(self, request):
        response = await super().execute(request)
        if request.tool_name != "research.inspect":
            return response
        result = InspectionResult.model_validate(response.content)
        excerpt = f"By {AUTHOR}. This guide includes an example.\n"
        excerpt += SOURCE_CODE if self.case in CODE_CASES else PROSE
        excerpt += "\nThe guide continues with additional material."
        observation = result.observation.model_copy(
            update={
                "excerpt": excerpt,
                "source_title": TITLE,
                "content_sha256": hashlib.sha256(excerpt.encode()).hexdigest(),
            }
        )
        result = result.model_copy(
            update={"observation": observation, "total_characters": len(excerpt)}
        )
        if self.case in DISPLAY_CASES:
            return response.model_copy(update={"content": result.model_dump(mode="json")})
        settings = await PostgresCapabilities(self.database).current()
        permissions = tuple(
            SourceOperationPermission(
                source_url=URL,
                operation=operation,
                basis="ADMIN_PUBLIC",
                authorization_ref=f"admin-public:v0.1:{settings.version}:{operation}",
                admin_settings_version=settings.version,
            )
            for operation in ("fetch", "inspect", "store")
        )
        rights_ref = permissions[-1].authorization_ref
        result = result.model_copy(
            update={
                "observation": observation.model_copy(update={"source_origin_ref": rights_ref}),
                "rights_ref": rights_ref,
                "lineage_rights_refs": (rights_ref,),
                "operation_permissions": permissions,
                "acquisition_origin": "INDEPENDENT_ORIGINAL",
            }
        )
        return response.model_copy(update={"content": result.model_dump(mode="json")})


class QuotationModel(ResearchModel):
    def __init__(self, database, case):
        super().__init__(database, "brief-attention")
        self.case = case
        if case == "partial":
            self.mode = "partial"

    def proposal(self, value, operation_ref):
        basis = "DISPLAY_GRANT" if self.case in DISPLAY_CASES else "EXCEPTION_REVIEW_REQUIRED"
        assert set(value["quotation_sources"].values()) == {basis}
        result = super().proposal(value, operation_ref)
        claim = (
            "The guide demonstrates doubling an input with a function."
            if self.case in CODE_CASES
            else "The guide recommends checks before and after accepting the change."
        )
        result["outcome"]["findings"][0]["claim"] = claim
        result["assessments"][0].update(
            {
                "claim": claim,
                "supporting_excerpt": SOURCE_CODE if self.case in CODE_CASES else PROSE,
            }
        )
        result["briefing"]["findings"][0]["text"] = claim
        result["briefing"]["summary"] = claim
        limits = [GAP] if self.case == "partial" else []
        result["outcome"]["unmet_requirements"] = limits
        result["outcome"]["limitations"] = limits
        result["briefing"]["limitations"] = limits
        return result

    async def generate(self, request, output_type):
        try:
            return await self.generate_fixture(request, output_type)
        except Exception:
            traceback.print_exc()
            raise

    async def generate_fixture(self, request, output_type):
        value = json.loads(request.input_json)
        if output_type is QuotedRenderingResponse:
            return self.render_quotation(value)
        if output_type is QuotedFidelityResponse:
            return self.review_quotation(value)
        if self.case in WORKING_CASES and output_type is RenderingResponse:
            assert request.prompt_version.startswith("brief-composition-v0.17-no-quotes-v0.1")
            return self.render_quotation(value)
        if self.case in WORKING_CASES and output_type is FidelityResponse:
            assert request.prompt_version == "brief-fidelity-v0.17-no-quotes-v0.1"
            return self.review_quotation(value)
        if issubclass(output_type, ResearchReviewResponse) and "delivery_instructions" in (
            output_type.model_fields
        ):
            response = await super().generate(request, SufficiencyResearchReviewResponse)
            output = response.output
            output["delivery_instructions"] = [
                {
                    "kind": "WORKING_EXAMPLE"
                    if self.case in WORKING_CASES
                    else "EXACT_SOURCE_EXAMPLE"
                    if self.case in CODE_CASES
                    else "EXACT_QUOTATION",
                    "finding_refs": [
                        f["finding_ref"] for f in value["proposal"]["outcome"]["findings"]
                    ],
                    "requirement_index": 0,
                }
            ]
            return response.model_copy(
                update={"output": output_type.model_validate(output).model_dump(mode="json")}
            )
        response = await super().generate(request, output_type)
        if request.prompt_version.startswith("formation-"):
            output = response.output
            goal = output["working_intent"]["goal"]
            output["working_intent"]["requirements"] = [
                {
                    "meaning": {**goal, "text": requested_text(self.case)},
                    "strength": "REQUIRED",
                    "polarity": "INCLUDE",
                    "condition": None,
                }
            ]
            return response.model_copy(
                update={"output": output_type.model_validate(output).model_dump(mode="json")}
            )
        return response

    def render_quotation(self, value):
        package = value["rendering_package"]
        assert "approved_research" not in package
        context = package["authorized_rendering_context"]
        (finding,) = context["selected_findings"]
        (instruction,) = context["delivery_instructions"]
        assert instruction["finding_refs"] == [finding["finding_ref"]]
        working = self.case in WORKING_CASES
        if working:
            assert context["quotation_candidates"] == []
            assert instruction["kind"] == "WORKING_EXAMPLE"
        else:
            (candidate,) = context["quotation_candidates"]
            basis = "DISPLAY_GRANT" if self.case in DISPLAY_CASES else "INDIA_DEMO_FAIR_DEALING"
            assert candidate["basis"] == basis
        rendered_context = json.dumps(value)
        for withheld in (PROSE, SOURCE_CODE, requested_text(self.case)):
            assert json.dumps(withheld)[1:-1] not in rendered_context
        partial = self.case == "partial"
        quotations = (
            []
            if partial or working
            else [
                {
                    "finding_ref": candidate["finding_ref"],
                    "assessment_ref": candidate["assessment_ref"],
                }
            ]
        )
        summary = {
            "good": "Check the change carefully around the point when you accept it.",
            "reversed": "Finish all checks before you accept the change.",
            "granted-code": "The example demonstrates how to double an input.",
            "partial": "The guide demonstrates a simple way to double a number.",
            **dict.fromkeys(WORKING_CASES, finding["claim"]),
        }[self.case]
        return scripted(
            {
                "result": {
                    "outcome": "RENDERED",
                    "package_fingerprint": package["package_fingerprint"],
                    **({} if working else {"quotations": quotations}),
                    "content": {
                        "title": "Synthetic reviewed brief",
                        "summary": {"text": summary, "finding_refs": [finding["finding_ref"]]},
                        "findings": [
                            {
                                "finding_ref": finding["finding_ref"],
                                "citation_observation_refs": finding["citation_observation_refs"],
                                "text": ILLUSTRATION
                                if partial
                                else f"{finding['claim']} {WORKING_EXAMPLES}"
                                if working
                                else finding["claim"],
                            }
                        ],
                        "uncertainties": context["required_uncertainties"],
                        "limitations": context["required_limitations"],
                        "unresolved_requirements": context["unresolved_requirements"],
                    },
                }
            }
        )

    def review_quotation(self, value):
        approved = value["rendering_package"]["approved_research"]
        assert approved["requirements"]["requirements"][0]["meaning"]["text"] == requested_text(
            self.case
        )
        working = self.case in WORKING_CASES
        if working:
            assert value["quotations"] == []
            assert WORKING_EXAMPLES in value["brief"]["findings"][0]["text"]
            judgments = []
        elif self.case == "partial":
            assert value["quotations"] == []
            assert value["brief"]["unresolved_requirements"] == [GAP]
            assert value["brief"]["findings"][0]["text"] == ILLUSTRATION
            judgments = []
        else:
            (quote,) = value["quotations"]
            code = self.case == "granted-code"
            assert quote["text"] == (SOURCE_CODE if code else PROSE)
            judgments = [
                {
                    "assessment_ref": quote["assessment_ref"],
                    "verdict": "ACCEPT",
                    "purpose": None if code else "PRIVATE_RESEARCH",
                    "work_ref": "synthetic-guide",
                    "work_title": TITLE,
                    "author": AUTHOR,
                    "reason": "This is the requested example."
                    if code
                    else "The passage shows timing.",
                    "contains_computer_code": code,
                }
            ]
        rejected = self.case == "reversed"
        return scripted(
            {
                "verdict": "REJECT" if rejected else "ACCEPT",
                "summary": "Scripted workflow review",
                **({} if working else {"quotation_judgments": judgments}),
                "objections": [
                    {
                        "severity": "MATERIAL",
                        "category": "PRESENTATION",
                        "message": "The summary moves the post-acceptance check earlier.",
                        "context_refs": [approved["outcome"]["outcome_ref"]],
                    }
                ]
                if rejected
                else [],
            }
        )


def scripted(output):
    return ModelResponse(output=output, provider="test", model="test", usage=ModelUsage())


def pilot_application(dsn, case):
    app, research, program = application(
        dsn,
        "brief-attention",
        model_factory=lambda db, _: QuotationModel(db, case),
        tools_factory=lambda db, sessions, _: QuotationTools(db, sessions, case),
    )
    research.sessions.source_storage_check = research.rights.validate_retained_source
    snapshot = research_capability_snapshot(
        reader_composition=False,
        inspection_feedback=False,
        html_selection=False,
        pdf_inspection=False,
    )
    snapshot["versions"]["brief-selected-writing"] = "v0.2"
    snapshot["versions"][QUOTATION_DELIVERY_CAPABILITY] = QUOTATION_DELIVERY_VERSION
    research.research_capabilities = snapshot
    return app, research, program


async def poll(call, complete):
    async with asyncio.timeout(60):
        while True:
            value = await call()
            if complete(value):
                return value
            await asyncio.sleep(0.2)


@pytest.mark.parametrize(
    "case", ["good", "reversed", "granted-code", "partial", *sorted(WORKING_CASES)]
)
def test_quotation_policy_research_journey(research_worker, monkeypatch, tmp_path, case):
    monkeypatch.setattr(
        ResearchApplicationService, "start", observe_launch(ResearchApplicationService.start)
    )
    research_worker(case, module="tests.runtime.test_quotation_pilot_workflow", startup_timeout=90)

    async def exercise():
        app, research, program = pilot_application(DSN, case)
        flags = {
            "enable_brief_composition": True,
            "enable_attention_intelligence": True,
            "allow_fetch_all_public": True,
            "allow_inspect_all_public": True,
            "allow_store_all_public": True,
        }
        settings = await PostgresCapabilities(app.database).current()
        retained = {name: getattr(settings, name) for name in flags}
        await set_capabilities(app.database, **flags)
        try:
            await exercise_with_pilot(app, research, program)
        finally:
            await set_capabilities(app.database, **retained)

    async def exercise_with_pilot(app, research, program):
        await install(app, program)
        product = product_api(app, Authentication())
        product.research = product.workbench.research = research
        token = "quote-pilot-" + uuid4().hex
        owner = Principal(user_id="runtime-test:" + token)
        product.workbench.dev_owners = frozenset({owner})
        api = RuntimeAPI(app, Authentication(), product=product)
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=api), base_url="http://test"
        ) as client:
            headers = {"Authorization": "Bearer " + token}
            created = await client.post(
                "/api/v1/tracking",
                headers=headers,
                json={"message": requested_text(case)},
            )
            assert created.status_code == 202, created.json()
            path = "/api/v1/tracking/" + created.json()["id"]

            async def tracking():
                await product.service.reconcile_presentations()
                return await client.get(path, headers=headers)

            saved = await poll(tracking, lambda item: item.json()["state"] in {"saved", "error"})
            assert saved.json()["state"] == "saved", saved.json()
            started = await client.post(
                path + "/research",
                headers={**headers, "If-Match": saved.headers["etag"]},
                json={},
            )
            assert started.status_code == 202, started.json()
            ref = started.json()["run_id"]
            research_result = await poll(
                lambda: client.get(path + "/research/" + ref, headers=headers),
                lambda item: item.json()["status"] in {"COMPLETED", "FAILED"},
            )
            if research_result.json()["status"] != "COMPLETED":
                runtime = await research.sessions.runtime_record(owner, ref)
                logs = "\n".join(p.read_text(encoding="utf-8") for p in tmp_path.glob("*.log"))
                pytest.fail(f"{runtime.snapshot.error if runtime else None}\n{logs[-12000:]}")
            composition = await PostgresFinalBriefs(app.database).composition(owner, ref)
            assert composition["fidelity_version"] == "brief-fidelity-v0.17"
            fidelity = composition["attempts"][-1]["fidelity"]
            assert fidelity["verdict"] == ("REJECT" if case == "reversed" else "ACCEPT")
            listing = (await client.get(path + "/briefs", headers=headers)).json()["briefs"]
            if case == "reversed":
                assert research_result.json()["final_brief_status"] == "WITHHELD"
                assert not listing
                return
            (brief,) = listing
            result = await client.get(path + "/briefs/" + brief["brief_id"], headers=headers)
            assert result.status_code == 200, result.json()
            detail = result.json()
            if case in WORKING_CASES:
                finding = detail["content"]["findings"][0]
                assert WORKING_EXAMPLES in finding["text"]
                assert finding["citation_observation_refs"]
                assert not detail.get("quotations")
                assert PROSE not in finding["text"]
            elif case == "partial":
                assert detail["assessment"] == "PARTIAL"
                assert detail["content"]["unresolved_requirements"] == [GAP]
                assert detail["content"]["findings"][0]["text"] == ILLUSTRATION
                assert not detail.get("quotations")
                assert SOURCE_CODE not in result.text
            else:
                (quote,) = detail["quotations"]
                assert quote["text"] == (SOURCE_CODE if case == "granted-code" else PROSE)
                assert quote["author"] == AUTHOR
                source = next(
                    s for s in detail["sources"] if s["observation_ref"] == quote["observation_ref"]
                )
                assert source["source_url"] == URL and source["source_title"] == TITLE

    run(exercise())


if __name__ == "__main__":
    main(pilot_application)
