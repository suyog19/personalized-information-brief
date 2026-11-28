"""Gemini all-null provider_options, from live 2026-11-27 Snapshot failures; synthetic transport."""

import asyncio
import json

import httpx
import pytest

from pib.adapters.model.gemini import GeminiModelAdapter
from pib.agents.research.inspection_denials import GuardedResearchDecision
from pib.model.models import ModelRequest

NULL_PROVIDERS = {
    "tavily": None,
    "parallel": None,
    "brave_web": None,
    "brave_news": None,
    "perplexity": None,
    "firecrawl": None,
}

# The exact decision shape Gemini 3.5 Flash Lite returned on the failed runs.
LIVE_DECISION = {
    "specializations": [],
    "provider_options": NULL_PROVIDERS,
    "revalidation_reason": None,
    "discovery_choices": [],
    "discovery_capability_ref": "pib.snapshot.metadata.v0.1",
    "registry_options": None,
    "action": "search",
    "knowledge_query": None,
    "skill": "discovery",
    "summary": "Searching snapshot metadata for PEP 779 and Python 3.14 free-threading.",
    "gaps": ["Need to inspect PEP 779."],
    "query": "PEP 779 free-threaded Python 3.14",
    "url": None,
    "offset": 0,
    "section": None,
    "recheck_denial": None,
}


def _generate(monkeypatch: pytest.MonkeyPatch, decision: dict) -> object:
    original = httpx.AsyncClient
    body = {
        "candidates": [
            {"content": {"parts": [{"text": json.dumps(decision)}]}, "finishReason": "STOP"}
        ],
        "usageMetadata": {"promptTokenCount": 100, "candidatesTokenCount": 20},
        "responseId": "synthetic",
    }

    class MockClient(original):  # type: ignore[misc, valid-type]
        def __init__(self, **kwargs: object) -> None:
            kwargs["transport"] = httpx.MockTransport(lambda _: httpx.Response(200, json=body))
            super().__init__(**kwargs)

    monkeypatch.setattr(httpx, "AsyncClient", MockClient)
    adapter = GeminiModelAdapter(api_key="synthetic-key", model="gemini-3.5-flash-lite")
    request = ModelRequest(
        operation_ref="res_1:research-action:0:decide",
        instructions="Return JSON.",
        input_json="{}",
        prompt_version="test-v0.1",
        output_schema_version="test-v0.1",
        max_output_tokens=512,
    )
    return asyncio.run(adapter.generate(request, GuardedResearchDecision))


def test_all_null_provider_options_become_absent(monkeypatch: pytest.MonkeyPatch) -> None:
    response = _generate(monkeypatch, LIVE_DECISION)
    output = response.output  # type: ignore[attr-defined]
    assert output["action"] == "search"
    assert output["provider_options"] is None


def test_choice_level_all_null_provider_options_become_absent(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    decision = {
        **LIVE_DECISION,
        "provider_options": None,
        "action": "search_parallel",
        "query": None,
        "discovery_capability_ref": None,
        "discovery_choices": [
            {
                "query": "PEP 779 support criteria",
                "discovery_capability_ref": "pib.snapshot.metadata.v0.1",
                "registry_options": None,
                "provider_options": NULL_PROVIDERS,
                "revalidation_reason": None,
            },
            {
                "query": "Python 3.14 free-threading status",
                "discovery_capability_ref": "pib.snapshot.metadata.v0.1",
                "registry_options": None,
                "provider_options": NULL_PROVIDERS,
                "revalidation_reason": None,
            },
        ],
    }
    output = _generate(monkeypatch, decision).output  # type: ignore[attr-defined]
    assert [c["provider_options"] for c in output["discovery_choices"]] == [None, None]
