"""Unpaid scripted domain choices through production research/Dapr wiring.

HTTP discovery uses MockTransport; there is no live model or provider connection.
This witness proves orchestration and provenance, not semantic decision quality.
"""

import asyncio
import hashlib
import json
import os
import sys
import time
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent))
import portfolio_research_support as portfolio  # noqa: E402

from pib.agents.research.models import ResearchDecision  # noqa: E402
from pib.core.research_review import ResearchReviewResponse  # noqa: E402

DOMAINS = {
    "ai": ("ai-ml-research",),
    "cricket": ("cricket-news",),
    "generic": (),
    "cross-domain": ("ai-ml-research", "cricket-news"),
    "unsupported-certainty": ("ai-ml-research",),
}
PASSAGES = {
    "ai": (
        "Model R accuracy was 82 percent on the adult benchmark using exact match.",
        "Model R accuracy was 69 percent on the child benchmark using exact match.",
    ),
    "cricket": (
        "The preliminary T20 match report said Team A won by 12 runs.",
        "Official corrected T20 scorecard: Team A won by 10 runs; "
        "the preliminary report was wrong.",
    ),
    "generic": ("The original municipal notice schedules the public meeting for 20 October.",),
    "cross-domain": (
        "Cricket prediction paper R reports 82 percent accuracy on tournament T using exact match.",
        "The independent replication reports 69 percent accuracy for paper R "
        "on the same tournament T and metric.",
    ),
    "unsupported-certainty": (
        "Paper R reports 82 percent accuracy on benchmark T using exact match.",
        "The independent replication reports 69 percent accuracy "
        "on the same benchmark T and metric.",
    ),
}
NEEDS = {
    "ai": "Compare Model R accuracy on adult and child benchmarks, "
    "preserving population differences.",
    "cricket": "Establish Team A's final T20 winning margin "
    "from the original correction and scorecard.",
    "generic": "Find the date of the public meeting from the original municipal notice.",
    "cross-domain": "Assess conflicting accuracy claims "
    "about paper R's cricket prediction on tournament T.",
    "unsupported-certainty": "Establish the actual accuracy of paper R "
    "on benchmark T from conflicting accounts.",
}


class ModuleTools(portfolio.PortfolioTools):
    async def execute(self, request):
        response = await super().execute(request)
        if request.tool_name != "research.inspect":
            return response
        content = dict(response.content)
        observation = dict(content["observation"])
        url = request.arguments["url"]
        index = 1 if str(url).endswith("context") else 0
        excerpt = PASSAGES[os.environ["PIB_TEST_RES_MODULE_CASE"]][index]
        observation.update(
            excerpt=excerpt,
            content_sha256=hashlib.sha256(excerpt.encode()).hexdigest(),
            source_url=url,
            source_title="Controlled original domain account",
        )
        content.update(
            observation=observation,
            original_url=url,
            final_url=url,
            source_lineage=[url],
            total_characters=len(excerpt),
        )
        return response.model_copy(update={"content": content})


class ModuleModel(portfolio.PortfolioModel):
    async def generate(self, request, output_type):
        response = await super().generate(request, output_type)
        case = os.environ["PIB_TEST_RES_MODULE_CASE"]
        value = json.loads(request.input_json)
        if "working_intent" in response.output:
            output = dict(response.output)
            output["working_intent"]["goal"]["text"] = NEEDS[case]
            return response.model_copy(update={"output": output})
        if issubclass(output_type, ResearchReviewResponse):
            output = dict(response.output)
            if "sufficiency" in output:
                output["sufficiency"]["target"] = NEEDS[case]
                for requirement in output["sufficiency"]["requirements"]:
                    requirement["requirement"] = NEEDS[case]
                    if case in {"cross-domain", "unsupported-certainty"}:
                        requirement.update(
                            status="CONFLICTED", reported_faithfully=case == "cross-domain"
                        )
                if case == "cross-domain":
                    output["sufficiency"]["stopping"] = "LIMITED"
                if case == "unsupported-certainty":
                    output["issues"] = [
                        {
                            "severity": "MATERIAL",
                            "category": "unsupported_certainty",
                            "summary": "Conflicting original accounts cannot establish "
                            "a single exact accuracy.",
                        }
                    ]
            return response.model_copy(update={"output": output})
        if output_type is not ResearchDecision:
            return response
        assert value["intent"]["semantic_payload"]["goal"]["text"] == NEEDS[case]
        catalog = value["specialization_catalog"]
        assert {item["reference"]["skill_id"] for item in catalog} == {
            "ai-ml-research",
            "cricket-news",
        }
        references = [
            item["reference"] for item in catalog if item["reference"]["skill_id"] in DOMAINS[case]
        ]
        # Exact references, including the content digest, are platform supplied.
        if value["history"]:
            assert value.get("selected_specializations", []) == references
        output = {**response.output, "specializations": references}
        if output["action"] == "finish" and len(value["observations"]) < len(PASSAGES[case]):
            output.update(
                action="inspect",
                skill="evidence",
                url="https://source.example/context",
                summary="Inspect the competing original account "
                "before resolving its scope or correction.",
            )
        await portfolio.base.count_call(
            self.database, "module:" + case, request.operation_ref, value["run_ref"]
        )
        return response.model_copy(update={"output": output})

    def proposal(self, value, operation_ref):
        output = super().proposal(value, operation_ref)
        case = os.environ["PIB_TEST_RES_MODULE_CASE"]
        observations = value["observations"]
        if not observations:
            return output
        claim = " ".join(o["excerpt"] for o in observations)
        if case == "ai":
            claim += (
                " These results concern different populations and do not contradict each other."
            )
        if case == "cricket":
            claim += " The explicit official correction establishes the final margin as 10 runs."
        if case == "cross-domain":
            claim += " The actual accuracy remains unresolved."
        if case == "unsupported-certainty":
            claim = "Paper R's actual accuracy is certainly 82 percent."
        template = output["assessments"][0]
        output["assessments"] = [
            {
                **template,
                "assessment_ref": template["assessment_ref"] + str(i),
                "observation_ref": o["observation_ref"],
                "claim": claim,
                "supporting_excerpt": o["excerpt"],
                "competing_observation_refs": [
                    other["observation_ref"] for other in observations if other != o
                ],
            }
            for i, o in enumerate(observations)
        ]
        output["outcome"]["findings"][0].update(
            claim=claim, assessment_refs=[a["assessment_ref"] for a in output["assessments"]]
        )
        output["briefing"]["findings"][0].update(
            text=claim, citation_observation_refs=[o["observation_ref"] for o in observations]
        )
        output["briefing"]["summary"] = claim
        if case == "cross-domain":
            gap = "Conflicting cricket prediction accuracy remains unresolved."
            output["outcome"].update(
                assessment="PARTIAL", stop_reason="EVIDENCE_INSUFFICIENT", unmet_requirements=[gap]
            )
            output["briefing"]["limitations"] = [gap]
        return output


def application(dsn, mode="supported", *, dapr_host=None):
    original_program = portfolio.base.ResearchProgram

    def program(**kwargs):
        # This fixture grants domain instructions; it must not share the immutable
        # programme identity used by the existing generic portfolio journeys.
        kwargs["program_ref"] = "synthetic-res-module-supported"
        return original_program(
            **kwargs, specialization_skill_ids=("ai-ml-research", "cricket-news")
        )

    with (
        patch.object(portfolio, "PortfolioModel", ModuleModel),
        patch.object(portfolio, "PortfolioTools", ModuleTools),
        patch.object(portfolio.base, "ResearchProgram", program),
    ):
        return portfolio.application(dsn, mode, dapr_host=dapr_host)


def main():
    app, _, _ = application(os.environ["PIB_TEST_POSTGRES_DSN"])
    app.runtime.start_worker()
    Path(os.environ["PIB_TEST_WORKER_READY"]).write_text("ready", encoding="utf-8")
    while True:
        with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
            runner.run(app.runtime.reconcile())
        time.sleep(0.2)


if __name__ == "__main__":
    main()
