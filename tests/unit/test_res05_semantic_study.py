"""Unpaid controls for the paid study's accounting and Development inputs."""

import json
from types import SimpleNamespace

import pytest

from pib.agents.research.models import ResearchInput, ResearchInspectionWindow
from pib.core.research import ResearchPublication
from pib.core.research_review import validate_research_proposal
from pib.model.models import ModelResponse, ModelUsage
from pib.tools.research import InspectRequest
from scripts.res05_semantic_study import (
    FOLLOWUP,
    MODEL,
    PLAN,
    ObservedProvider,
    controlled_inspector,
    fixtures,
)
from tests.presentation_support import run


@pytest.mark.parametrize("path", [PLAN, FOLLOWUP], ids=["initial", "followup"])
def test_development_candidates_reach_semantic_review_without_structural_shortcuts(path):
    plan = json.loads(path.read_text())
    assert plan["partition"] == "DEVELOPMENT"
    indexed = fixtures()
    assert len({c["id"] for c in plan["cases"]}) == len(plan["cases"])
    for case in plan["cases"]:
        fixture = indexed[case["fixture"]]
        context = ResearchInput.model_validate(case.get("input", fixture["input"]))
        if case["mode"] == "review":
            proposal = ResearchPublication.model_validate(
                case.get("candidate", fixture["candidate"])
            )
            validate_research_proposal(context.intent, proposal, context.observations)


def provider(*, model=MODEL, cached=20, service_tier="default"):
    class Provider:
        last_response_metadata = {
            "model": model,
            "service_tier": service_tier,
            "usage": {
                "input_tokens": 100,
                "output_tokens": 30,
                "input_tokens_details": {"cached_tokens": cached},
            },
        }

        async def generate(self, request, output_type):
            return ModelResponse(
                output={},
                provider="openai",
                model=model,
                usage=ModelUsage(input_tokens=100, output_tokens=30),
            )

    return Provider()


def test_observed_usage_settles_actual_uncached_cached_output_cost(tmp_path):
    response = run(
        ObservedProvider(provider(), tmp_path).generate(
            SimpleNamespace(operation_ref="fixture:accounting"), dict
        )
    )
    assert response.usage.cost_usd == pytest.approx(0.000464)
    assert len(list(tmp_path.glob("*-response.json"))) == 1


@pytest.mark.parametrize(
    "override",
    [{"model": "unexpected"}, {"cached": None}, {"cached": 101}, {"service_tier": "unknown"}],
)
def test_unsettled_usage_retains_raw_response_and_fails_before_settlement(tmp_path, override):
    with pytest.raises(ValueError, match="Unsettled"):
        run(
            ObservedProvider(provider(**override), tmp_path).generate(
                SimpleNamespace(operation_ref="fixture:accounting"), dict
            )
        )
    assert len(list(tmp_path.glob("*-response.json"))) == 1


def test_recovery_transport_serves_only_known_source_and_preserves_window_boundary():
    case = next(
        c for c in json.loads(FOLLOWUP.read_text())["cases"] if c["mode"] == "controlled-recovery"
    )
    inspector = controlled_inspector(case["controlled_source"])
    first = run(
        inspector.inspect(
            InspectRequest(url="https://source.example/doc", max_characters=case["first_window"]),
            "fixture:first",
        )
    )
    assert first.truncated
    assert case["known_passage"] not in first.observation.excerpt
    safe = first.text_offset + len(first.observation.excerpt)
    window = ResearchInspectionWindow(
        observation_ref=first.observation.observation_ref,
        offset=first.text_offset,
        total_characters=first.total_characters,
        source_type=first.source_type,
        truncated=first.truncated,
        continuation_offset=safe,
    )
    context = ResearchInput.model_validate(case["input"])
    body = context.model_dump()
    body.update(
        observations=(context.observations[0], first.observation), inspection_windows=(window,)
    )
    assert ResearchInput.model_validate(body).inspection_windows[0].continuation_offset == safe
    forged = window.model_copy(update={"continuation_offset": safe + 49})
    with pytest.raises(ValueError, match="continuation offset differs"):
        ResearchInput.model_validate({**body, "inspection_windows": (forged,)})
    assert (
        "continuation_offset"
        not in window.model_copy(update={"continuation_offset": None}).model_dump()
    )
    recovered = run(
        inspector.inspect(
            InspectRequest(url="https://source.example/doc", offset=safe),
            "fixture:results",
        )
    )
    assert recovered.observation.excerpt == case["known_passage"]
    denied = run(
        inspector.inspect(
            InspectRequest(url="https://source.example/invented"), "fixture:unknown-url"
        )
    )
    assert denied.observation is None or denied.observation.excerpt is None
