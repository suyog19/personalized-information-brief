"""Unpaid test-only provider/source transports over the normal demo entrypoint.

Never loaded by production or dev.py. Uses real model selection, credentials,
ledger, privacy adapters, Agent #1, learning, Research, review and publication.
Fixture judgments establish wiring, not semantic quality/provider acceptance.
"""

import json
from collections import Counter
from contextlib import asynccontextmanager
from types import SimpleNamespace

import httpx

from pib.adapters.model.local_knowledge_privacy import (
    NarrativePrivacyDecision,
    PrivacyDecision,
    TaskPrivacyDecision,
)
from pib.adapters.openai.scoped_model import ScopedOpenAIModel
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


def correction_output(value):
    """Scripted owner-statement echo for the HTTP/browser management journey."""
    result = learning_output()
    evidence = value["evidence"][0]
    statement = evidence["excerpt"]
    change = result["changes"][0]
    if statement.startswith("Correct narrative "):
        for item in value["current_narratives"]:
            prefix = f"Correct narrative {item['id']} at version {item['version']}. My correction: "
            if statement.startswith(prefix):
                statement = statement.removeprefix(prefix)
                change.update(
                    operation="REFINE",
                    affected_refs=[{"id": item["id"], "version": item["version"]}],
                )
                break
        else:
            result.update(assessment="NO_CHANGE", changes=[])
            return result
    change["supporting_evidence_refs"] = [evidence["ref"]]
    change["proposed_narratives"][0].update(prose=statement, evidence_refs=[evidence["ref"]])
    return result


def install():
    from pib.application.services.research import ResearchApplicationService

    original_read = ResearchApplicationService.read
    original_current = ResearchApplicationService.current

    async def diagnosed_read(self, *args, **kwargs):
        try:
            return await original_read(self, *args, **kwargs)
        except Exception as error:
            # Synthetic TEST-only stack locations; no request bodies or credentials.
            import traceback

            print("academic-read-error:", type(error).__name__, flush=True)
            for frame in traceback.extract_tb(error.__traceback__):
                print(frame.filename, frame.lineno, frame.name, flush=True)
            raise

    ResearchApplicationService.read = diagnosed_read

    async def diagnosed_current(self, *args, **kwargs):
        try:
            return await original_current(self, *args, **kwargs)
        except Exception as error:
            import traceback

            print("academic-current-error:", type(error).__name__, flush=True)
            for frame in traceback.extract_tb(error.__traceback__):
                print(frame.filename, frame.lineno, frame.name, flush=True)
            raise

    ResearchApplicationService.current = diagnosed_current

    class DirectSourceModel(ResearchModel):
        def proposal(self, value, operation_ref):
            result = super().proposal(value, operation_ref)
            snapshots = [s for s in value["observations"] if s.get("snapshot")]
            if snapshots:
                # A generic quotation fixture, never a semantic-effectiveness witness.
                claim = snapshots[0]["excerpt"].splitlines()[1]
                for assessment in result["assessments"]:
                    assessment.update(claim=claim, supporting_excerpt=claim)
                for finding in result["outcome"]["findings"]:
                    finding["claim"] = claim
                for finding in result["briefing"]["findings"]:
                    finding["text"] = claim
                result["briefing"]["summary"] = claim
                return result
            for assessment in result["assessments"]:
                assessment["supporting_excerpt"] = ORIGINAL
            return result

    class FixtureCallCounts:
        """Only the scripted provider's attempt counter; application DB is unchanged."""

        def __init__(self):
            self.counts = Counter()

        @asynccontextmanager
        async def transaction(self):
            yield self

        async def execute(self, query, parameters=None):
            if query.startswith("INSERT"):
                self.counts[parameters[0]] += 1

            async def fetchone():
                return {"attempts": self.counts[parameters[0]] if parameters else 0}

            return SimpleNamespace(fetchone=fetchone)

    fixture = DirectSourceModel(FixtureCallCounts(), "supported")
    calls = Counter()

    # TEST bookkeeping only. The real Runtime/evidence/financial stores remain in
    # PostgreSQL; the fixture must not require a manual DDL seed on a clean demo.
    from tests.runtime import integrated_research_support as support

    async def count_fixture_call(database, kind, operation_ref, run_ref):
        calls["fixture:" + kind] += 1

    support.count_call = count_fixture_call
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
            if value["mode"] == "CORRECTION":
                result = correction_output(value)
            elif value["current_narratives"]:
                result = learning_output()
                result.update(assessment="NO_CHANGE", changes=[])
            else:
                result = learning_output()
                refs = [item["ref"] for item in value["evidence"]]
                result["changes"][0]["supporting_evidence_refs"] = refs
                draft = result["changes"][0]["proposed_narratives"][0]
                draft.update(prose="Prefers concise explanations.", evidence_refs=refs)
        elif issubclass(output_type, ResearchDecision) and any(
            c["provider_ref"] == "pib-snapshot" for c in value.get("discovery_capabilities", [])
        ):
            if value["observations"]:
                result = {"action": "finish", "skill": "synthesis", "summary": "Finish fixture"}
            elif value["candidates"]:
                result = {
                    "action": "inspect",
                    "skill": "inspection",
                    "summary": "Inspect a snapshot candidate",
                    "url": value["candidates"][0]["url"],
                }
            else:
                result = {
                    "action": "search",
                    "skill": "discovery",
                    "summary": "Search the pinned library",
                    "query": value["intent"]["semantic_payload"]["goal"]["text"][:1000],
                    "discovery_capability_ref": value["discovery_capabilities"][0][
                        "capability_ref"
                    ],
                }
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
            content = result.get("content", result)
            if isinstance(content.get("summary"), dict) and "approved_research" in value:
                findings = value["approved_research"]["outcome"]["findings"]
                if findings:
                    content["summary"]["text"] = findings[0]["claim"]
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

    async def checked_generate(self, request, output_type):
        try:
            return await generate(self, request, output_type)
        except Exception as error:
            # This entrypoint is exclusively synthetic TEST data. Retain the
            # fixture failure class/key, never provider request bodies or keys.
            print(
                "academic-fixture-error:",
                output_type.__name__,
                type(error).__name__,
                str(error) if isinstance(error, (KeyError, AssertionError)) else "",
                flush=True,
            )
            raise

    ScopedOpenAIModel.generate = checked_generate
    original = research.create_research_tool_provider

    def source_provider(**kwargs):
        provider = original(**kwargs)

        async def resolver(host):
            assert host == "source.example", host
            return ("93.184.216.34",)

        async def source(request):
            calls["live_source_requests"] += 1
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
