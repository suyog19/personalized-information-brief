"""Actual Research integration with fixed decisions and licensed HTTP fixtures."""

import json
from types import SimpleNamespace
from unittest.mock import AsyncMock

import httpx
import pytest

from pib.agents.research.models import ResearchCandidate
from pib.application.research_capabilities import component_versions, research_capability_snapshot
from pib.bootstrap import research_execution as module
from pib.tools.models import ToolPolicy, ToolResponse
from pib.tools.research import DiscoveryCandidate, InspectionResult, InspectRequest, SearchResult
from tests.presentation_support import run
from tests.unit.test_research_dialogue_execution import fixture, runtime_record
from tests.unit.test_research_source_tools import inspector


def test_html_admission_is_optional_and_legacy_snapshot_cannot_inherit_it(monkeypatch):
    _, launch, *_ = fixture(monkeypatch)
    for enabled in (False, True):
        start = launch.start.model_copy(
            update={
                "input": {
                    **launch.start.input,
                    "research_capabilities": research_capability_snapshot(html_selection=enabled),
                },
                "versions": launch.start.versions.model_copy(
                    update={"capability_versions": {"html-inspection": "v0.2"}}
                ),
            }
        )
        assert (component_versions(start).get("html-inspection") == "v0.2") == enabled
        assert launch.start.versions == start.versions.model_copy(
            update={"capability_versions": launch.start.versions.capability_versions}
        )


@pytest.mark.parametrize("enabled", [False, True])
def test_inspection_then_discovery_keeps_leads_and_versioned_coordinates(monkeypatch, enabled):
    async def exercise():
        execution, launch, _, _, model, sessions, observations = fixture(monkeypatch)
        versions = launch.start.versions.model_copy(
            update={
                "capability_versions": {
                    "research-inspection-feedback": "v0.2",
                    **({"html-inspection": "v0.2"} if enabled else {}),
                }
            }
        )
        launch = launch.model_copy(
            update={"start": launch.start.model_copy(update={"versions": versions})}
        )
        sessions.value = launch
        requests, permits, results = [], [], []

        async def generate(req, output_type):
            model.calls.append(req)
            return SimpleNamespace(
                output=(
                    {
                        "action": "inspect",
                        "skill": "inspection",
                        "summary": "Inspect original",
                        "url": f"https://source.example/doc{len(model.calls)}",
                    }
                    if len(model.calls) <= 2
                    else {
                        "action": "search",
                        "skill": "discovery",
                        "summary": "Discover independent study",
                        "query": "public astronomy measurements",
                    }
                )
            )

        model.generate = generate
        execution.tools.policy = lambda _: ToolPolicy(max_cost_usd=0, timeout_seconds=30)
        execution.tools.revalidate = AsyncMock()

        class Tool:
            def __init__(self, **kwargs):
                pass

            async def execute(self, req):
                requests.append(req)
                if req.tool_name == "research.inspect":
                    page_number = len(requests)

                    def page(request):
                        if request.url.path == "/robots.txt":
                            return httpx.Response(404)
                        return httpx.Response(
                            200,
                            headers={"content-type": "text/html"},
                            text="<main><h1>Independent measurement</h1><p>Rate 7 Hz ±2 Hz.</p>"
                            + '<a href="/lead0">Existing study</a>'
                            + "".join(
                                f'<a href="/locator{page_number}-{i}">Document {i}</a>'
                                for i in range(19)
                            )
                            + "</main>",
                        )

                    result = await inspector(page).inspect(
                        InspectRequest.model_validate(req.arguments), req.operation_ref
                    )
                    results.append(result)
                else:
                    result = SearchResult(
                        status="OK",
                        reason="Controlled metadata",
                        candidates=(
                            DiscoveryCandidate(
                                url="https://source.example/new-lead",
                                title="New study",
                                source_rights_eligible=True,
                            ),
                        ),
                    )
                return ToolResponse(content=result.model_dump(mode="json"), cost_usd=0)

        monkeypatch.setattr(module, "RuntimeTool", Tool)

        async def store_source(*args):
            sessions.sources = (*sessions.sources, args[-2])
            permits.append(args[-1])

        sessions.store_source = store_source
        original = [
            ResearchCandidate(
                url=f"https://source.example/lead{i}",
                title="Original title",
                discovery_capability_refs=("exa.metadata.v0.1",),
            )
            for i in range(10)
        ]
        record = await runtime_record(execution, launch, observations)
        record = record.model_copy(
            update={
                "working_state": {
                    **record.working_state,
                    "candidates": [c.model_dump(mode="json") for c in original],
                }
            }
        )
        for _ in range(3):
            step = await execution.step(record)
            if len(requests) == 1:
                lead0 = next(
                    c for c in step.working_state["candidates"] if c["url"].endswith("lead0")
                )
                assert bool(lead0["discovery_capability_refs"]) == enabled
            # A checkpoint round trip must not lose projection attribution/version.
            record = type(record).model_validate_json(
                record.model_copy(update={"working_state": step.working_state}).model_dump_json()
            )
        candidates = record.working_state["candidates"]
        assert len(candidates) <= 40
        assert len(model.calls) == len(requests) == 3
        assert all(("extraction_version" in r.arguments) == enabled for r in requests[:2])
        assert all(p.extraction_version == ("v0.2" if enabled else None) for p in permits)
        assert all(
            w.get("extraction_version") == ("v0.2" if enabled else None)
            for w in record.working_state["inspection_windows"]
        )
        if enabled:
            for candidate in original:
                assert candidate.model_dump(mode="json") in candidates
            assert next(c for c in candidates if c["url"].endswith("new-lead"))[
                "discovery_capability_refs"
            ]
            assert sum(bool(c.get("navigation_locator")) for c in candidates) == 29
        else:
            # Exact old overwrite and tail-selection behavior remains pinned.
            assert not any(c["url"].endswith("lead0") for c in candidates)
            assert not any(c.get("navigation_locator") for c in candidates)
        assert all(InspectionResult.model_validate_json(r.model_dump_json()) == r for r in results)
        assert json.loads(model.calls[-1].input_json)["history"]

    run(exercise())
