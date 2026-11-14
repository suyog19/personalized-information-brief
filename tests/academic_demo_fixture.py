"""Unpaid test-only provider/source transports over the normal demo entrypoint.

Never loaded by production or dev.py. Uses real model selection, credentials,
ledger, privacy adapters, Agent #1, learning, Research, review and publication.
Fixture judgments establish wiring, not semantic quality/provider acceptance.
"""

import json
import os
from collections import Counter

import httpx

from pib.adapters.model.local_knowledge_privacy import (
    NarrativePrivacyDecision,
    PrivacyDecision,
    TaskPrivacyDecision,
)
from pib.adapters.openai.scoped_model import ScopedOpenAIModel
from pib.adapters.postgres.database import Database
from pib.agents.knowledge_learning.models import LearningResponse
from pib.agents.research.models import ResearchDecision
from pib.bootstrap import research
from pib.model.models import ModelResponse, ModelUsage
from tests.runtime.integrated_research_support import ResearchModel

PREFERENCE = "I prefer concise explanations."
SOURCE = "https://source.example/measurement"
ORIGINAL = "The laboratory reported a numeric value of forty-two."


def learning_output():
    return {
        "assessment": "USEFUL_CHANGE",
        "changes": [
            {
                "operation": "CREATE",
                "affected_refs": [],
                "supporting_evidence_refs": [],
                "proposed_narratives": [
                    {
                        "prose": "",
                        "basis": "EXPLICIT",
                        "applicability": "Explanation preference",
                        "evidence_refs": [],
                    }
                ],
                "rationale": "NEW_EVIDENCE",
            }
        ],
        "semantic_review": {
            "outcome": "PASS",
            "evidence_grounded": True,
            "meaning_preserved": True,
            "scope_preserved": True,
            "uncertainty_preserved": True,
            "privacy_permitted": True,
            "findings": ["NO_DEFECT"],
        },
    }


def install():
    class DirectSourceModel(ResearchModel):
        def proposal(self, value, operation_ref):
            result = super().proposal(value, operation_ref)
            for assessment in result["assessments"]:
                assessment["supporting_excerpt"] = ORIGINAL
            return result

    fixture = DirectSourceModel(Database(os.environ["PIB_POSTGRES_DSN"]), "supported")
    fixture.database.test_tables_precreated = True
    calls = Counter()
    from pib.bootstrap.developer_auth import LocalLogin

    normal_login = LocalLogin.__call__

    async def fixture_marker(self, scope, receive, send):
        if scope["type"] == "http" and scope["path"] == "/__academic_demo_fixture":
            await send({"type": "http.response.start", "status": 200, "headers": []})
            await send(
                {
                    "type": "http.response.body",
                    "body": json.dumps(dict(calls, fixture=True)).encode(),
                }
            )
        else:
            await normal_login(self, scope, receive, send)

    LocalLogin.__call__ = fixture_marker

    async def generate(self, request, output_type):
        value = json.loads(request.input_json)
        calls[output_type.__name__] += 1
        if request.prompt_version.startswith("formation-"):
            context = value.get("advisory_personalization", {})
            if context.get("narratives"):
                assert context["outcome"] == "AVAILABLE"
                calls["personalized_formation"] += 1
            elif context.get("outcome") == "DISABLED":
                calls["disabled_personalization"] += 1
        if output_type in (PrivacyDecision, NarrativePrivacyDecision):
            excerpt = (
                PREFERENCE if value["mode"] == "EXCERPT" and PREFERENCE in value["text"] else ""
            )
            result = {"decision": "PERMIT", "minimized_excerpt": excerpt}
            if output_type is NarrativePrivacyDecision:
                result["reason"] = "PERMITTED"
        elif output_type is TaskPrivacyDecision:
            result = {"decision": "PERMIT", "reason": "PERMITTED"}
        elif output_type is LearningResponse:
            if value["current_narratives"]:
                result = learning_output()
                result.update(assessment="NO_CHANGE", changes=[])
            else:
                result = learning_output()
                refs = [item["ref"] for item in value["evidence"]]
                result["changes"][0]["supporting_evidence_refs"] = refs
                draft = result["changes"][0]["proposed_narratives"][0]
                draft.update(prose="Prefers concise explanations.", evidence_refs=refs)
        elif issubclass(output_type, ResearchDecision) and not value["history"]:
            assert value["discovery_available"] is False
            assert not value["source_scopes"]  # No grant invented for fixture URL.
            result = {
                "action": "inspect",
                "skill": "inspection",
                "summary": "Inspect supplied public URL",
                "url": SOURCE,
            }
        else:
            response = await fixture.generate(request, output_type)
            result = response.output
            # The deterministic Agent #1 fixture normally uses a generic goal.
            # Retain the actual user expression, including their direct locator.
            if "working_intent" in result:
                result["working_intent"]["goal"]["text"] = value["latest_user_input"][
                    "original_expression"
                ]
        print("academic-fixture:", output_type.__name__, flush=True)
        return ModelResponse(
            output=output_type.model_validate(result).model_dump(mode="json"),
            provider="openai",
            model=self.model,
            usage=ModelUsage(input_tokens=10, output_tokens=10, cost_usd=0.00012),
        )

    ScopedOpenAIModel.generate = generate
    original = research.create_research_tool_provider

    def source_provider(**kwargs):
        provider = original(**kwargs)

        async def resolver(host):
            assert host == "source.example", host
            return ("93.184.216.34",)

        async def source(request):
            assert request.url.host == "93.184.216.34"
            assert request.headers["Host"] == "source.example"
            print("academic-fixture-source:", request.url.path, flush=True)
            if request.url.path == "/robots.txt":
                return httpx.Response(200, text="User-agent: *\nAllow: /\n")
            assert request.url.path == "/measurement"
            return httpx.Response(
                200,
                text=f"<html><title>Measurement</title><p>{ORIGINAL}</p></html>",
                headers={"content-type": "text/html"},
            )

        provider.inspection.resolver = resolver
        provider.inspection.transport = httpx.MockTransport(source)
        return provider

    research.create_research_tool_provider = source_provider


if __name__ == "__main__":
    install()
    from pib.bootstrap.developer_runtime import main

    main()
