"""The labelled transport fixture consumes actual canonical input shapes."""

import asyncio
import json
from types import SimpleNamespace

from pib.adapters.openai.scoped_model import ScopedOpenAIModel
from pib.agents.research.models import ResearchDecision
from pib.application.services.research import ResearchApplicationService
from pib.bootstrap import research
from pib.bootstrap.developer_auth import LocalLogin
from pib.model.models import ModelRequest
from tests import academic_demo_fixture
from tests.runtime import integrated_research_support
from tests.unit.test_research_agent import context
from tests.unit.test_snapshot_tools import tools


def test_snapshot_fixture_searches_normal_canonical_goal_without_a_topic_route(monkeypatch):
    # Register original values so all fixture-only patches are restored at teardown.
    monkeypatch.setattr(ScopedOpenAIModel, "generate", ScopedOpenAIModel.generate)
    monkeypatch.setattr(LocalLogin, "__call__", LocalLogin.__call__)
    monkeypatch.setattr(ResearchApplicationService, "read", ResearchApplicationService.read)
    monkeypatch.setattr(ResearchApplicationService, "current", ResearchApplicationService.current)
    monkeypatch.setattr(
        research, "create_research_tool_provider", research.create_research_tool_provider
    )
    monkeypatch.setattr(
        integrated_research_support, "count_call", integrated_research_support.count_call
    )
    academic_demo_fixture.install()
    provider, _, _ = tools()
    payload = context().model_dump(mode="json")
    payload["discovery_capabilities"] = [
        c.model_dump(mode="json") for c in provider.discovery_catalog()
    ]
    request = ModelRequest(
        operation_ref="snapshot-fixture-shape",
        input_json=json.dumps(payload),
        instructions="Scripted test only",
        prompt_version="research-fixture",
        output_schema_version="research-fixture",
        max_output_tokens=1000,
    )
    response = asyncio.run(
        ScopedOpenAIModel.generate(SimpleNamespace(model="gpt-6-sol"), request, ResearchDecision)
    )
    assert response.output["action"] == "search"
    assert response.output["query"] == payload["intent"]["semantic_payload"]["goal"]["text"]
    assert response.output["discovery_capability_ref"] == "pib.snapshot.metadata.v0.1"
