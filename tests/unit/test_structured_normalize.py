"""Provider-neutral structured-output cleanup: rules, and the same result through every adapter."""

import asyncio
import copy
import json
from unittest.mock import patch

import httpx
import pytest
from openai import AsyncOpenAI

from pib.adapters.model.anthropic import AnthropicModelAdapter
from pib.adapters.model.anthropic_schema import AnthropicSchema
from pib.adapters.model.gemini import GeminiModelAdapter
from pib.adapters.model.openai_compatible import OpenAICompatibleAdapter
from pib.adapters.openai.model import OpenAIModelAdapter
from pib.agents.research.inspection_denials import GuardedResearchDecision
from pib.model.models import ModelRequest
from pib.model.schema import structured_schema
from pib.model.structured_normalize import normalize_structured_output
from tests.unit.test_gemini_provider_options import LIVE_DECISION, NULL_PROVIDERS

REQUEST = ModelRequest(
    operation_ref="res_1:research-action:0:decide",
    instructions="Return JSON.",
    input_json="{}",
    prompt_version="test-v0.1",
    output_schema_version="test-v0.1",
    max_output_tokens=512,
)


def normalized(decoded: dict) -> dict:
    return normalize_structured_output(copy.deepcopy(decoded), GuardedResearchDecision)


# ---- rules ---------------------------------------------------------------------------------


def test_all_null_provider_options_become_absent_at_top_level_and_in_choices():
    out = normalized(LIVE_DECISION)
    assert out["provider_options"] is None
    parallel = {
        **LIVE_DECISION,
        "action": "search_parallel",
        "discovery_choices": [{"query": "q", "provider_options": dict(NULL_PROVIDERS)}],
    }
    assert normalized(parallel)["discovery_choices"][0]["provider_options"] is None


def test_partly_set_provider_options_are_kept():
    decision = {
        **LIVE_DECISION,
        "provider_options": {**NULL_PROVIDERS, "tavily": {"topic": "news"}},
    }
    assert normalized(decision)["provider_options"]["tavily"] == {"topic": "news"}


def test_fields_irrelevant_to_the_action_are_cleared():
    inspect = normalized(
        {**LIVE_DECISION, "action": "inspect", "url": "https://example.org/a", "query": "left over"}
    )
    assert (inspect["query"], inspect["discovery_capability_ref"], inspect["url"]) == (
        None,
        None,
        "https://example.org/a",
    )
    finish = normalized({**LIVE_DECISION, "action": "finish", "url": "https://x", "offset": 9})
    assert (finish["url"], finish["offset"], finish["query"]) == (None, 0, None)


def test_long_free_text_is_trimmed_without_losing_the_question():
    long_query = "free threaded python " * 30 + " site:python.org"
    out = normalized({**LIVE_DECISION, "query": long_query, "gaps": ["g"] * 30})
    assert len(out["query"]) <= 380 and "site:" not in out["query"]
    assert len(out["gaps"]) == 20


def test_null_for_a_field_with_a_default_uses_the_default_and_no_default_is_left_alone():
    out = normalized({**LIVE_DECISION, "offset": None, "specializations": None})
    assert out["offset"] == 0 and list(out["specializations"]) == []
    # A required field without a default must stay null so validation reports it,
    # never be filled with Pydantic's "undefined" marker.
    assert normalized({**LIVE_DECISION, "summary": None})["summary"] is None


def test_unknown_null_keys_are_dropped():
    assert "invented" not in normalized({**LIVE_DECISION, "invented": None})


def test_select_question_without_candidates_becomes_free_text():
    decoded = {
        "decision": {
            "kind": "REQUEST_USER_INPUT",
            "request": {"response_mode": "SINGLE_SELECT", "candidates": []},
        }
    }
    out = normalize_structured_output(decoded, GuardedResearchDecision)
    assert out["decision"]["request"]["response_mode"] == "FREE_TEXT"
    assert out["decision"]["request"]["allow_free_text"] is True


def test_review_cannot_cite_tool_receipts_and_unsupported_established_is_downgraded():
    decoded = {
        "issues": [{"observation_refs": ["obs_1", "tool:abc"]}],
        "sufficiency": {
            "requirements": [
                {"status": "ESTABLISHED", "observation_refs": ["tool:x"]},
                {"status": "ESTABLISHED", "observation_refs": ["obs_2"]},
            ],
            "claims": [{"observation_refs": ["tool:y", "obs_3"]}],
            "source_origins": [{"observation_refs": ["tool:z"]}, {"observation_refs": ["obs_4"]}],
        },
    }
    out = normalize_structured_output(decoded, GuardedResearchDecision)
    assert out["issues"][0]["observation_refs"] == ["obs_1"]
    assert [r["status"] for r in out["sufficiency"]["requirements"]] == [
        "UNINSPECTED",
        "ESTABLISHED",
    ]
    assert out["sufficiency"]["claims"][0]["observation_refs"] == ["obs_3"]
    assert out["sufficiency"]["source_origins"] == [{"observation_refs": ["obs_4"]}]


def test_inconclusive_outcome_keeps_claims_only_as_limitations():
    decoded = {
        "outcome": {
            "assessment": "INCONCLUSIVE",
            "findings": [{"claim": "A guess"}],
            "limitations": ["No source"],
        },
        "briefing": {"findings": [{"text": "A guess"}]},
        "assessments": [{"observation_ref": "tool:1"}, {"observation_ref": "obs_1"}],
    }
    out = normalize_structured_output(decoded, GuardedResearchDecision)
    assert out["outcome"]["findings"] == [] and out["briefing"]["findings"] == []
    assert out["outcome"]["limitations"] == ["No source", "A guess"]
    assert out["assessments"] == [{"observation_ref": "obs_1"}]


def test_non_objects_pass_through():
    assert normalize_structured_output([1, 2], GuardedResearchDecision) == [1, 2]


# ---- the same output through every adapter -----------------------------------------------------


def _patch_httpx(monkeypatch: pytest.MonkeyPatch, body: dict) -> None:
    original = httpx.AsyncClient

    class MockClient(original):  # type: ignore[misc, valid-type]
        def __init__(self, **kwargs: object) -> None:
            kwargs["transport"] = httpx.MockTransport(lambda _: httpx.Response(200, json=body))
            super().__init__(**kwargs)

    monkeypatch.setattr(httpx, "AsyncClient", MockClient)


def _gemini(monkeypatch):
    text = json.dumps(LIVE_DECISION)
    _patch_httpx(
        monkeypatch,
        {
            "candidates": [{"content": {"parts": [{"text": text}]}, "finishReason": "STOP"}],
            "usageMetadata": {"promptTokenCount": 100, "candidatesTokenCount": 20},
            "responseId": "synthetic",
        },
    )
    return GeminiModelAdapter(api_key="synthetic-key", model="gemini-3.5-flash-lite")


def _openrouter(monkeypatch):
    _patch_httpx(
        monkeypatch,
        {
            "id": "synthetic",
            "choices": [
                {
                    "message": {"content": json.dumps(LIVE_DECISION)},
                    "finish_reason": "stop",
                }
            ],
            "usage": {"prompt_tokens": 100, "completion_tokens": 20},
        },
    )
    return OpenAICompatibleAdapter(
        provider="openrouter", api_key="synthetic-key", model="openrouter/free"
    )


def _anthropic_wire(value, projection=None, schema=None):
    """Encode a domain value the way Claude returns it (open objects as JSON strings)."""
    projection = projection or AnthropicSchema(structured_schema(GuardedResearchDecision))
    schema = projection.domain if schema is None else schema
    if projection.encoded(schema):
        return json.dumps(value)
    resolved = projection.resolve(schema)
    if resolved is not schema:
        return _anthropic_wire(value, projection, resolved)
    if "anyOf" in schema:
        for child in schema["anyOf"]:
            try:
                wire = _anthropic_wire(value, projection, child)
                projection.validate_wire(wire, child)
                return wire
            except ValueError:
                continue
        raise ValueError("no wire branch")
    if isinstance(value, dict) and "properties" in schema:
        props = schema["properties"]
        return {
            k: _anthropic_wire(v, projection, props[k]) if k in props else v
            for k, v in value.items()
        }
    if isinstance(value, list) and "items" in schema:
        return [_anthropic_wire(v, projection, schema["items"]) for v in value]
    return value


def _anthropic(monkeypatch):
    _patch_httpx(
        monkeypatch,
        {
            "id": "msg_synthetic",
            "model": "claude-sonnet-5-5",
            "stop_reason": "end_turn",
            "content": [{"type": "text", "text": json.dumps(_anthropic_wire(LIVE_DECISION))}],
            "usage": {
                "input_tokens": 100,
                "output_tokens": 20,
                "cache_read_input_tokens": 0,
                "cache_creation_input_tokens": 0,
            },
        },
    )
    return AnthropicModelAdapter(api_key="synthetic-key", model="claude-sonnet-5-5")


def _openai(monkeypatch):
    body = {
        "id": "resp_synthetic",
        "object": "response",
        "created_at": 0,
        "status": "completed",
        "model": "gpt-6-sol",
        "output": [
            {
                "id": "msg_synthetic",
                "type": "message",
                "role": "assistant",
                "status": "completed",
                "content": [
                    {"type": "output_text", "text": json.dumps(LIVE_DECISION), "annotations": []}
                ],
            }
        ],
        "usage": {
            "input_tokens": 100,
            "output_tokens": 20,
            "total_tokens": 120,
            "input_tokens_details": {"cached_tokens": 0},
            "output_tokens_details": {"reasoning_tokens": 0},
        },
    }

    def client(**kwargs):
        transport = httpx.MockTransport(lambda _: httpx.Response(200, json=body))
        return AsyncOpenAI(**kwargs, http_client=httpx.AsyncClient(transport=transport))

    with patch("pib.adapters.openai.model.AsyncOpenAI", client):
        return OpenAIModelAdapter(api_key="synthetic-key", model="gpt-6-sol")


@pytest.mark.parametrize("make", [_gemini, _openrouter, _anthropic, _openai])
def test_every_adapter_returns_the_same_cleaned_decision(monkeypatch, make):
    adapter = make(monkeypatch)
    response = asyncio.run(adapter.generate(REQUEST, GuardedResearchDecision))
    output = response.output
    assert output["action"] == "search"
    assert output["provider_options"] is None
    assert output["query"] == LIVE_DECISION["query"]


def test_trailing_commas_are_tolerated_but_other_syntax_errors_are_not():
    from pib.model.structured_normalize import loads_structured_json

    live = '{"source_origins": [{"observation_refs": ["obs_1",\n        ], "common_origin": "x"}],}'
    assert loads_structured_json(live) == {
        "source_origins": [{"observation_refs": ["obs_1"], "common_origin": "x"}]
    }
    # Commas inside strings are content, not syntax.
    assert loads_structured_json('{"a": "x,]", "b": [1, 2]}') == {"a": "x,]", "b": [1, 2]}
    with pytest.raises(json.JSONDecodeError):
        loads_structured_json('{"a": [1 2]}')
